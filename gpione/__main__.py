import argparse
from . import calibrate

def main():
    parser = argparse.ArgumentParser(prog="gpione")
    parser.add_argument("command", choices=["calibrate"])
    parser.add_argument("pin", type=int)
    args = parser.parse_args()
    print("Active:", calibrate(args.pin))

if __name__ == "__main__":
    main()
