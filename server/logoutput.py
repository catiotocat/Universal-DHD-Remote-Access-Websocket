from datetime import datetime

def warn(text):
    print(f"\033[33m{text}\033[0m")

def error(text):
    print(f"\033[91m{text}\033[0m")

def info(text):
    print(text)

def detail(text):
    print(f"\033[96m{text}\033[0m")