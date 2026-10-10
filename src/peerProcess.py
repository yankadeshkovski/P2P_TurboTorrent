import sys
from socket import *

def peerProcess(peerId):
    print(peerId)

    firstPeer = False
    lastPeer = False

    with open("PeerInfo.cfg", "r") as f:
        numLines = len(f.readlines())
        f.seek(0)

        for i, line in enumerate(f):
            if (line.startswith(str(peerId)) and i == 0):
                firstPeer = True
                lastPeer = False
            elif (line.startswith(str(peerId)) and i == numLines - 1):
                firstPeer = False
                lastPeer = True
        
        f.seek(0)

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

    # serverName = 'localhost'
    # serverPort = port
    # clientSocket = socket(AF_INET, SOCK_STREAM)
    # clientSocket.connect((serverName, serverPort))
    


if __name__ == "__main__":
    peerProcess(int(sys.argv[1]))