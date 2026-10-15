import sys
from socket import *
import time

handshakeMessage = "P2PFILESHARINGPROJ".encode()

def peerProcess(Id):
    print(Id)

    firstPeer = False
    lastPeer = False

    connectToTheseFriends = []

    with open("PeerInfo.cfg", "r") as f:
        numLines = len(f.readlines())
        f.seek(0)

        # determines if peer is first or last or neither to handle later TCP listen and connect logic
        for i, line in enumerate(f):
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

        # knows its own information plus the ones it needs to send a TCP request to
        for line in f: 
            if line.startswith(str(Id)):
                parts = line.split()
                host = parts[1]
                port = int(parts[2])
                hasFile = True if parts[3] == "1" else False
                break

            if not line.startswith(str(Id)): # finding TCP connections to make
                parts = line.split()
                connectToTheseFriends.append((parts[0], parts[1], parts[2], parts[3]))

    # just setting important varaibles for later use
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

    numPieces = fileSize // pieceSize + 1
    lastPieceSize = fileSize % pieceSize
    # print(numPieces)
    # print(lastPieceSize)

    # bit field based off of previous information in config files... ended up using a regular array since we just need to store 1s and 0s
    # this might have to switch soon
    if hasFile:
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

        print("host listening") # DEBUGGING TOOL CURRENTLY


    # client side TCP connections (reaching out)
    if not firstPeer:
        for i in range(len(connectToTheseFriends)):
            clientName = connectToTheseFriends[i][1]
            clientPort = connectToTheseFriends[i][2]
            clientSocket = socket(AF_INET, SOCK_STREAM)

            try: 
                clientSocket.connect((clientName, int(clientPort)))
                # starting the handshake here
                clientSocket.send(fullHandshake)

                message = clientSocket.recv(32)

                # print(message[28:]) DEBUGGING
                # print(connectToTheseFriends[i][0])

                if message[:18] != handshakeMessage or message[28:].decode() != connectToTheseFriends[i][0]:
                    clientSocket.close()
                    print(message)
                    print("client side: broken connection", Id, " and ", message[28:].decode(), "Broken on Handshake") # DEBUGGING TOOL CURRENTLY
                    break

                # keeping track of my peers
                peerId.append(connectToTheseFriends[i][0])
                peerSockets[connectToTheseFriends[i][0]] = clientSocket
                peerIPandPort[connectToTheseFriends[i][0]] = (clientName, clientPort)
            except socket.error: 
                print("client side: broken connection", Id, " and ", message[28:].decode(), "Broken on Connection") # DEBUGGING TOOL CURRENTLY
                clientSocket.close()

    # connecting to client sockets as a server
    # handling recv messages from other hosts too
    # also needs to house the main logic now? 
    while True:
        connectionSocket, addr = serverSocket.accept()

        # server receives handshake and needs to verify and then send it own back
        message = connectionSocket.recv(32)
        if message[:18] == handshakeMessage:
            connectionID = int(message[28:])
            connectionSocket.send(fullHandshake)

            # keeping track of my peers
            peerId.append(connectionID) 
            peerSockets[connectionID] = connectionSocket
            peerIPandPort[connectionID] = addr
        else:
            connectionSocket.close()
            print("server side: connection broken", Id, " and ", message[28:].decode()) # DEBUGGING TOOL CURRENTLY

# takes in type of message and the rawData 
# returns full message to send
# (need to create a function that creates rawData for each message)
    # Each message encoding will be different or at least to some degree. IE. bitfield needs to be turned into a string somehow
def messageCreator(messageType, rawData) -> str: 
    match messageType:
        case "choke":
            numericType = 0
        case "unchoke":
            numericType = 1
        case "interested":
            numericType = 2
        case "not interested":
            numericType = 3
        case "have":
            numericType = 4
        case "bitfield":
            numericType = 5
        case "request":
            numericType = 6
        case "price":
            numericType = 7

    encodedType = str(numericType).encode()
    encodedMessageLength = str(len(rawData + encodedType)).encode().rjust(4, bytes(1))

    return(encodedMessageLength + encodedType + rawData)

# Parses a message into messageType and the prunedRawData
# We will still need to convert it back to normal data at some point because it isn't just a string but some sort of data structure
def messageParser(rawData) -> (int, str):
    messageLength = rawData[:4]
    messageType = rawData[4:5]
    prunedData = rawData[5:]

    return (int(messageType.decode()), prunedData)



if __name__ == "__main__":
    #peerProcess(int(sys.argv[1]))
    message = messageCreator("not interested", handshakeMessage)
    print(message)
    messageParser(message)