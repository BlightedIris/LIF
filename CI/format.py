# This python file will serve to format files according to linting rules of verilator

def format(outcomes):
    for proc in outcomes:
        if proc.stderr:
            print(proc.stderr)