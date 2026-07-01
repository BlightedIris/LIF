from pathlib import Path
from ptsv import load_model, CompilerConfig
from logging import getLogger

logger = getLogger(__name__)


def main(model_path: Path, config: CompilerConfig):
    model = load_model(model_path)
    export_dir = Path(config.export_dir)
    model.generate_network(export_dir, config.network_name)
