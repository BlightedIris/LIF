"""Test bench for the Quartus project generator.

None of this can be compiled here - there is no Quartus on the machine that
runs the tests - so what is checked is everything that would make the project
fail to open or synthesise the wrong thing: that every source the design needs
is listed, that nothing is listed twice, that the top level connects the
network to the JTAG bridge with matching widths, and that the pins a board
cannot supply are left as placeholders rather than invented.
"""

import sys
import tempfile
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent.parent / "network"))

from designs.layers.hidden_layer import HiddenLayer
from designs.layers.input_layer import InputLayer
from designs.networks.network import Network
from designs.networks.quartus import (
    CYCLONE_V_SX,
    TOP,
    Board,
    generate_project,
)

OUTPUTS = 10


def make_network(core_counts=1) -> Network:
    torch.manual_seed(0)
    return Network(
        layers=[
            InputLayer(neuron_count=64, input_range=255),
            HiddenLayer(neuron_count=32, sparsity=0.2, in_features=64),
            HiddenLayer(
                neuron_count=OUTPUTS, sparsity=0.5, in_features=32, inhibition=True
            ),
        ],
        core_counts=core_counts,
    ).to("cpu")


class TestProject(unittest.TestCase):
    def build(self, directory, core_counts=1, board=CYCLONE_V_SX):
        network = make_network(core_counts)
        generated = network.generate_network(Path(directory) / "rtl", "network")
        project = generate_project(generated, Path(directory) / "quartus", board)
        return network, generated, project

    def test_writes_the_four_files_quartus_needs(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            for path in (
                project.project_file,
                project.settings_file,
                project.constraints_file,
                project.top_file,
            ):
                self.assertTrue(path.exists(), path)

    def test_the_device_is_the_one_on_the_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            settings = project.settings_file.read_text()
            self.assertIn("set_global_assignment -name DEVICE 5CSXFC6D6F31C8ES", settings)
            self.assertIn('set_global_assignment -name FAMILY "Cyclone V"', settings)
            self.assertIn(f"-name TOP_LEVEL_ENTITY {TOP}", settings)

    def test_every_source_the_design_needs_is_listed(self):
        # A missing file here is a synthesis error much later, with a much
        # worse message, so it is worth checking directly.
        with tempfile.TemporaryDirectory() as tmp:
            network, generated, project = self.build(tmp, core_counts=[2, 2, 2])
            listed = {Path(path).name for path in project.sources}

            for path in network.source_files():
                self.assertIn(path.name, listed)
            for path in generated.layers:
                self.assertIn(Path(path).name, listed)
            self.assertIn(Path(generated.network).name, listed)
            self.assertIn(f"{TOP}.sv", listed)

    def test_no_source_is_listed_twice(self):
        # The generated layers live on the same search path the hand written
        # RTL is found through, so it would be easy to list them from both.
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            names = [Path(path).name for path in project.sources]
            self.assertEqual(len(names), len(set(names)), names)

    def test_the_jtag_bridge_is_in_the_source_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            names = {Path(path).name for path in project.sources}
            self.assertIn("jtag_image_source.sv", names)
            self.assertIn("image_loader.sv", names)
            self.assertIn("bram.sv", names)

    def test_every_listed_source_actually_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            for path in project.sources:
                self.assertTrue(Path(path).is_file(), path)

    def test_sources_are_written_as_paths_quartus_can_follow(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, project = self.build(tmp)
            settings = project.settings_file.read_text()
            listed = [
                line.split('"')[1]
                for line in settings.splitlines()
                if "SYSTEMVERILOG_FILE" in line
            ]
            self.assertEqual(len(listed), len(project.sources))
            for entry in listed:
                path = Path(entry)
                resolved = (
                    path if path.is_absolute() else project.settings_file.parent / path
                )
                self.assertTrue(resolved.is_file(), entry)


class TestTopLevel(unittest.TestCase):
    def top(self, directory, core_counts=1, board=CYCLONE_V_SX):
        network = make_network(core_counts)
        generated = network.generate_network(Path(directory) / "rtl", "network")
        project = generate_project(generated, Path(directory) / "quartus", board)
        return generated, project.top_file.read_text()

    def test_only_a_clock_and_a_reset_leave_the_chip(self):
        # Everything else goes over the USB-Blaster, which is the whole reason
        # this is buildable on a board with nothing else plugged in.
        with tempfile.TemporaryDirectory() as tmp:
            _, source = self.top(tmp)
            self.assertIn("input logic clk", source)
            self.assertIn("input logic rst_n", source)
            self.assertNotIn("load_data,\n    output", source)

    def test_the_jtag_bridge_is_wired_to_the_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, source = self.top(tmp)
            self.assertIn("sld_virtual_jtag", source)
            self.assertIn("jtag_image_source #(", source)
            self.assertIn(".load_data(load_data)", source)
            self.assertIn(".image_valid(image_valid)", source)
            self.assertIn(".start(run)", source)

    def test_the_status_word_matches_what_the_host_decodes(self):
        # host/network.py unpacks {spikes, done, image_valid}; if the order
        # here changes the host silently reads nonsense.
        with tempfile.TemporaryDirectory() as tmp:
            generated, source = self.top(tmp)
            self.assertIn(".status({spikes, done, image_valid})", source)
            self.assertIn(
                f"localparam int StatusWidth = {generated.output_neurons + 2};", source
            )

    def test_the_address_width_follows_the_input_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            generated, source = self.top(tmp, core_counts=[5, 1, 1])
            # 5 cores of 8 bit pixels no longer fit in 36 bits.
            self.assertEqual(generated.address_width, 40)
            self.assertIn("localparam int AddrWidth = 40;", source)

    def test_the_reset_button_is_synchronised(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, source = self.top(tmp)
            self.assertIn("rst_meta <= ~rst_n;", source)
            self.assertIn("rst      <= rst_meta;", source)

    def test_leds_are_only_wired_when_the_board_has_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, source = self.top(tmp)
            self.assertNotIn("output logic [", source.split(");")[0])

        with tempfile.TemporaryDirectory() as tmp:
            board = Board(
                name="with leds",
                device=CYCLONE_V_SX.device,
                led_pins=["PIN_AA1", "PIN_AA2"],
            )
            _, source = self.top(tmp, board=board)
            self.assertIn("output logic [1:0] led", source)
            self.assertIn("assign led[0] = spikes[0];", source)


class TestPins(unittest.TestCase):
    """Pins are the one thing that cannot be inferred from the design."""

    def settings(self, directory, board):
        network = make_network(1)
        generated = network.generate_network(Path(directory) / "rtl", "network")
        return generate_project(
            generated, Path(directory) / "quartus", board
        ).settings_file.read_text()

    def test_unknown_pins_are_commented_out_rather_than_invented(self):
        # A made up pin number would build and then not work, which is far
        # worse than a project that refuses to fit until you fill it in.
        with tempfile.TemporaryDirectory() as tmp:
            settings = self.settings(tmp, CYCLONE_V_SX)
            self.assertIn("# set_location_assignment PIN_??  -to clk", settings)
            self.assertIn("# set_location_assignment PIN_??  -to rst_n", settings)
            self.assertNotIn("\nset_location_assignment", settings)

    def test_known_pins_are_assigned(self):
        board = Board(
            name="known pins",
            device=CYCLONE_V_SX.device,
            clock_pin="PIN_AF14",
            reset_pin="PIN_AA14",
        )
        with tempfile.TemporaryDirectory() as tmp:
            settings = self.settings(tmp, board)
            self.assertIn("set_location_assignment PIN_AF14 -to clk", settings)
            self.assertIn("set_location_assignment PIN_AA14 -to rst_n", settings)
            self.assertIn('-name IO_STANDARD "3.3-V LVTTL" -to clk', settings)


class TestConstraints(unittest.TestCase):
    def constraints(self, directory, board=CYCLONE_V_SX):
        network = make_network(1)
        generated = network.generate_network(Path(directory) / "rtl", "network")
        return generate_project(
            generated, Path(directory) / "quartus", board
        ).constraints_file.read_text()

    def test_the_clock_period_follows_the_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("-period 20.000", self.constraints(tmp))

        board = Board(name="100MHz", device=CYCLONE_V_SX.device, clock_mhz=100.0)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("-period 10.000", self.constraints(tmp, board))

    def test_jtag_is_declared_asynchronous(self):
        # jtag_image_source crosses domains with a toggle handshake. Without
        # this the timing analyser tries to close paths between two clocks
        # that have no relationship, and fails for no reason.
        with tempfile.TemporaryDirectory() as tmp:
            constraints = self.constraints(tmp)
            self.assertIn("set_clock_groups -asynchronous", constraints)
            self.assertIn("altera_reserved_tck", constraints)


if __name__ == "__main__":
    unittest.main()
