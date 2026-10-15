import sys
from socket import *

handshakeMessage = "P2PFILESHARINGPROJ".encode()

def peerProcess(Id):
    print(Id)

    firstPeer = False
    lastPeer = False

    connectToTheseFriends = []

    with open("PeerInfo.cfg", "r") as f:
        numLines = len(f.readlines())
        f.seek(0)

        for i, line in enumerate(f): # determines if peer is first or last or neither to handle later TCP listen and connect logic
            if (line.startswith(str(Id)) and i == 0):
                firstPeer = True
                lastPeer = False
            elif (line.startswith(str(Id)) and i == numLines - 1):
                firstPeer = False
                lastPeer = True
        
        f.seek(0)
        # if (firstPeer):
        #     print("first")
        # if (lastPeer):
        #     print("last")

        for line in f: # knows its own information plus the ones it needs to send a TCP request to
            if line.startswith(str(Id)):
                parts = line.split()
                host = parts[1]
                port = int(parts[2])
                hasFile = True if parts[3] == "1" else False
                break
            if not line.startswith(str(Id)): # finding TCP connections to make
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
    # print(numPieces)
    # print(lastPieceSize)

    if hasFile: # bit field based off of previous information in config files... ended up using a regular array since we just need to store 1s and 0s
        bitfield = [1] * numPieces
    else:
        bitfield = [0] * numPieces

    # print(bitfield)

    # need to start creating TCP connections
    # need a way to store where all my conncetions are: 
    # map(peerId) -> (ip, host)
    # map(ip, host) -> clientSocket 
    # We can get client socket via just map[map[peerId]]

    peerId = []
    peerSockets = {}
    peerIPandPort = {}

    fullHandshake = handshakeMessage + bytes(10) + str(Id).encode().rjust(4, bytes(1))
    # print(len(bytes(1)))
    # print(fullHandshake)
    # print(len(fullHandshake))

    # server side TCP connections (being reached out to)
    if not lastPeer:
        serverPort = port
        serverSocket = socket(AF_INET, SOCK_STREAM)
        serverSocket.bind((host, serverPort))
        serverSocket.listen(1)
        print("client listening")
    # client side TCP connections (reaching out)
    if not firstPeer:
        for i in range(len(connectToTheseFriends)):
            clientName = connectToTheseFriends[i][1]
            clientPort = connectToTheseFriends[i][2]
            clientSocket = socket(AF_INET, SOCK_STREAM)

            try: 
                clientSocket.connect((clientName, int(clientPort)))
                clientSocket.send(fullHandshake)
                message = clientSocket.recv(32)
                if message[:18] is not handshakeMessage or message[28:] is not connectToTheseFriends[i][0]:
                    clientSocket.close()
                    print("broken connection") # DEBUGGING TOOL CURRENTLY
                    break
                peerId.append(connectToTheseFriends[i][0])
                peerSockets[connectToTheseFriends[i][0]] = clientSocket
                peerIPandPort[connectToTheseFriends[i][0]] = (clientName, clientPort)
            except socket.error: 
                clientSocket.close()

    # while True:
    #     connectionSocket, addr = serverSocket.accept()
    #     sentence = connectionSocket.recv(32)
    #     handshakeMaybe = sentence[:18]
    #     if handshakeMaybe is handshakeMessage:
    #         connectionID = int(sentence[28:])
    #         peerId.append(connectionId) 
    #         peerSockets(connectionID) = connectionSocket
    #         peerIPandPort(connectionID) = addr
    #     else:
    #         conectionSocket.close()

if __name__ == "__main__":
    peerProcess(int(sys.argv[1]))