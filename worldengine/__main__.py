import sys
from os import pardir, path

# "python worldengine" only puts this directory on the path, not the one that contains the package
sys.path.append(path.join(path.dirname(path.realpath(__file__)), pardir))

from worldengine.cli.main import main  # noqa: E402

if __name__ == "__main__":
    main()
