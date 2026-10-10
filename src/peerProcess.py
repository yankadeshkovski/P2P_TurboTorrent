import sys

def peerProcess(peerId):
    print(peerId)
    pNeighbors = []

    with open("PeerInfo.cfg", "r") as f:
        for line in f:
            if line.startswith(str(peerId)):
                parts = line.split()
                host = parts[1]
                port = int(parts[2])
                hasFile = True if parts[3] == "1" else False

    print(host)
    print(port)
    print(hasFile)

    with open("Common.cfg", "r") as f:
        for line in f:
            return

if __name__ == "__main__":
    peerProcess(int(sys.argv[1]))