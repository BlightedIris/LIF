class NoTemplateFile(Exception):
    def __init__(self, msg="No template file provided"):
        super().__init__(msg)