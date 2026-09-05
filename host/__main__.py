"""Send images to the board and print what it made of them.

    uv run python -m host --mnist 0 1 2 3        # classify four digits
    uv run python -m host --mnist 0 --loop       # cycle the same digit forever
    uv run python -m host --image digit.png      # anything Pillow can open

The design has to be built for the same shape as the model this loads, which
is what --cores is for: it is the core count the bitstream was generated with,
and it decides how the image is interleaved before it is sent.
"""

import argparse
import sys
import time
from pathlib import Path

import torch

from designs.networks.network import Network, build_network
from host.network import RemoteNetwork
from host.transport import LoopbackTransport, TransportError, VirtualJtagTransport

REPO = Path(__file__).resolve().parent.parent


def load_pixels(source: str) -> tuple[list[int], int | None]:
    """A flat list of 8 bit pixels, and the label if we happen to know it."""
    if source.startswith("mnist:"):
        sys.path.insert(0, (REPO / "designs/networks/test/network").as_posix())
        import mnist

        return mnist.load(int(source.split(":", 1)[1]))

    from PIL import Image

    image = Image.open(source).convert("L").resize((28, 28))
    return [int(value) for value in image.tobytes()], None


def build_model(core_counts, checkpoint: Path | None,
                network_config: Path | None = None) -> Network:
    model = build_network(core_counts, network_config)
    if checkpoint:
        model.load_state_dict(torch.load(checkpoint, map_location="cpu"))
    return model.to("cpu")


def render(pixels: list[int]) -> str:
    """A rough picture of what was sent, so a scrambled image is obvious."""
    shades = " .:-=+*#%@"
    rows = []
    for y in range(0, 28, 2):
        row = "".join(
            shades[min(len(shades) - 1, pixels[y * 28 + x] * len(shades) // 256)]
            for x in range(28)
        )
        rows.append(row)
    return "\n".join(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mnist", type=int, nargs="+", metavar="N",
                        help="Indices into the MNIST test set.")
    parser.add_argument("--image", type=str, nargs="+", metavar="PATH",
                        help="Image files, resized to 28x28 and greyscaled.")
    parser.add_argument("--cores", type=int, nargs="+", default=[1],
                        help="The core counts the bitstream was generated with.")
    parser.add_argument("--checkpoint", type=Path, default=None,
                        help="Trained weights, as saved by training_loop.py --save.")
    parser.add_argument("--timesteps", type=int, default=8)
    parser.add_argument("--loop", action="store_true",
                        help="Keep cycling the images until interrupted.")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="Seconds between images when looping.")
    parser.add_argument("--cable", type=str, default=None,
                        help="JTAG cable name; the first one found by default.")
    parser.add_argument("--network-config", type=Path, default=None,
                        help="YAML describing the network's shape. Must match "
                             "what the bitstream was built with.")
    parser.add_argument("--show", action="store_true",
                        help="Draw each image before sending it.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Pack and print without touching the board.")
    args = parser.parse_args(argv)

    sources = [f"mnist:{n}" for n in (args.mnist or [])] + list(args.image or [])
    if not sources:
        parser.error("give at least one --mnist index or --image path")

    cores = args.cores[0] if len(args.cores) == 1 else args.cores
    model = build_model(cores, args.checkpoint, args.network_config)
    layer = model.input_layer
    if layer is None:
        parser.error("the model has no input layer to send an image to")

    print(f"cores per layer : {model.core_counts}")
    print(f"image           : {layer.neurons_per_core} words of "
          f"{layer.interface.address_width} bits")

    if args.dry_run:
        transport = LoopbackTransport(shift_width=layer.interface.address_width)
    else:
        transport = VirtualJtagTransport(
            shift_width=layer.interface.address_width, hardware=args.cable
        )
        print(f"cable           : {transport.hardware}")

    board = RemoteNetwork(
        transport=transport,
        image_words=layer.neurons_per_core,
        output_neurons=model.interface.layers[-1].interface.neuron_count,
    )

    try:
        while True:
            for source in sources:
                pixels, label = load_pixels(source)
                words = layer.encode_image(pixels)

                if args.show:
                    print(render(pixels))

                if args.dry_run:
                    reference = model.reference_run(pixels, args.timesteps)
                    print(f"{source}: reference says {Network.classify(reference)}"
                          + (f", label {label}" if label is not None else ""))
                    continue

                winner, history = board.classify(words, args.timesteps)
                counts = [
                    sum(step[n] for step in history) for n in range(board.output_neurons)
                ]
                print(f"{source}: board says {winner}"
                      + (f", label {label}" if label is not None else "")
                      + f"  spikes {counts}")

                if args.interval and args.loop:
                    time.sleep(args.interval)

            if not args.loop:
                break
    except KeyboardInterrupt:
        print("\nstopped")
    except TransportError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        transport.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
