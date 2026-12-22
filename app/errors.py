class Problem(Exception):
    def __init__(self, code, message, field=None):
        self.code = code
        self.message = message
        self.field = field
