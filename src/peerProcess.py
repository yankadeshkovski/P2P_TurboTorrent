import sys
from socket import *

def peerProcess(peerId):
    print(peerId)

    firstPeer = False
    lastPeer = False

    connectToTheseFriends = []

    with open("PeerInfo.cfg", "r") as f:
        numLines = len(f.readlines())
        f.seek(0)

        for i, line in enumerate(f): # determines if peer is first or last or neither to handle later TCP listen and connect logic
            if (line.startswith(str(peerId)) and i == 0):
                firstPeer = True
                lastPeer = False
            elif (line.startswith(str(peerId)) and i == numLines - 1):
                firstPeer = False
                lastPeer = True
        
        f.seek(0)

        for line in f: # knows its own information plus the ones it needs to send a TCP request to
            if line.startswith(str(peerId)):
                parts = line.split()
                host = parts[1]
                port = int(parts[2])
                hasFile = True if parts[3] == "1" else False
                break
            if not line.startswith(str(peerId)): # finding TCP connections to make
                parts = line.split()
                connectToTheseFriends.append((parts[0], parts[1], parts[2], parts[3]))

    with open("Common.cfg", "r") as f: # just setting important varaibles for later use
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

    numPieces = fileSize // pieceSize + 1
    lastPieceSize = fileSize % pieceSize

    if hasFile: # bit field based off of previous information in config files... ended up using a regular array since we just need to store 1s and 0s
        bitfield = [1] * numPieces
    else:
        bitfield = [0] * numPieces
    
if __name__ == "__main__":
    peerProcess(int(sys.argv[1]))