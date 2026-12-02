class MissingFieldError(Exception):
    def __init__(self,field):
        self.message = f"Missing '{field}' field."

    def __str__(self):
        return self.message

class BadTypeError(Exception):
    def __init__(self,message):
        self.message = message

    def __str__(self):
        return self.message