# This file should only impact aesthetics of the file and correct non functional warnings
def eofnewline(file):
    with open(file, 'a') as f:
        content = f.read()
        if not content.endswith('\n'):
            f.write('\n')