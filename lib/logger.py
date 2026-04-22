import logging
import sys

def configure_global_logger():
    logging.basicConfig(
        encoding='utf-8',
        datefmt="%Y-%m-%d %H:%M:%S",
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        level=logging.DEBUG,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(filename="app.log", encoding='utf-8', mode='w+')
            ]
        )
