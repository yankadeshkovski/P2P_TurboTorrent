import sys

def peerProcess(peerId):
    print(peerId)

    with open("PeerInfo.cfg", "r") as f:
        for line in f:
            if line.startswith(str(peerId)):
                parts = line.split()
                host = parts[1]
                port = int(parts[2])
                hasFile = True if parts[3] == "1" else False

    with open("Common.cfg", "r") as f:
        for line in f:
            if line.startswith("NumberOfPreferredNeighbors"):
                numPreferredNeighbors = int(line.split()[1])
            elif line.startswith("UnchokingInterval"):
                unchokingInterval = int(line.split()[1])
            elif line.startswith("OptimisticUnchokingInterval"):
                optimisticUnchokingInterval = int(line.split()[1])
            elif line.startswith("FileName"):
                fileName = line.split()[1]
            elif line.startswith("FileSize"):
                fileSize = int(line.split()[1])
            elif line.startswith("PieceSize"):
                pieceSize = int(line.split()[1])


if __name__ == "__main__":
    peerProcess(int(sys.argv[1]))