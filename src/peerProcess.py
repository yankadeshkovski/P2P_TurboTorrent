import sys
from socket import *
import time
import threading

handshakeMessage = "P2PFILESHARINGPROJ".encode()

# need a way to store where all my conncetions are: 
# map(peerId) -> (ip, host)
# map(ip, host) -> clientSocket 
# We can get client socket via just map[map[peerId]]

# peerId = []
# peerSockets = {} 
# peerIPandPort = {}

# these could be unnecessary since im starting new threads... will keep if i need them later.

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

    largestSize = max(5 + ((numPieces+7)//8), 5 + pieceSize)
    # print(numPieces)
    # print(lastPieceSize)

    # bit field based off of previous information in config files... going to use a bit int... easy comparisons, hopefully. I was incorrect. This is terrible. 
    # this might have to switch soon (switched from array to 0b... not switching again)
    if hasFile:
        bitfield = (1 << numPieces) - 1
        # print(len(format(bitfield, 'b')))
        # print(numPieces)
    else:
        bitfield = 0b0

    # testMESSAGE = bitFieldCreator(bitfield, numPieces)

    # print(testMESSAGE)

    # print(format(bitFieldParser(messageParser(testMESSAGE)[1]), 'b'))

    # print(format(bitfield, 'b'))
    # print()
    # print()
    # print(bitfield)

    # need to start creating TCP connections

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

                # print(message[28:])
                # print(connectToTheseFriends[i][0])

                if message[:18] != handshakeMessage or message[28:].decode() != connectToTheseFriends[i][0]:
                    clientSocket.close()
                    print(message)
                    print("client side: broken connection", Id, " and ", message[28:].decode(), "Broken on Handshake") # DEBUGGING TOOL CURRENTLY
                    break

                # keeping track of my peers
                # peerId.append(connectToTheseFriends[i][0])
                # peerSockets[connectToTheseFriends[i][0]] = clientSocket
                # peerIPandPort[connectToTheseFriends[i][0]] = (clientName, clientPort)

                clientSocket.send(bitFieldCreator(bitfield, numPieces))
            except socket.error: 
                print("client side: broken connection", Id, " and ", message[28:].decode(), "Broken on Connection") # DEBUGGING TOOL CURRENTLY
                clientSocket.close()

    # connecting to client sockets as a server
    # handling recv messages from other hosts too
    # also needs to house the main logic now? 
    while True:
        accept_peers(serverSocket, largestSize, fullHandshake, bitfield, numPieces)

        # TODO

        # Having Issues with more than two connections now. I think it is because of threading and some concurrency
        # Need to look into this next

def accept_peers(serverSocket, largestSize, fullHandshake, bitlist, numPieces):
    while True:
        connectionSocket, addr = serverSocket.accept() 

        threading.Thread(target=handle_peers, args=(connectionSocket, addr, largestSize, fullHandshake, bitlist, numPieces), daemon=True).start()


def handle_peers(connectionSocket, addr, largestSize, fullHandshake, bitfield, numPieces):
    # server receives handshake and needs to verify and then send its own back
    message = connectionSocket.recv(32)
    if message[:18] == handshakeMessage:
        connectionID = int(message[28:])
        connectionSocket.send(fullHandshake)

        # keeping track of my peers
        # peerId.append(connectionID) 
        # peerSockets[connectionID] = connectionSocket might be unnecessary? unsure as of now, will keep in case i use later.
        # peerIPandPort[connectionID] = addr
    else:
        connectionSocket.close()
        print("server side: connection broken", Id, " and ", message[28:].decode())

    while True:
        message = connectionSocket.recv(largestSize)
        msgType, data = messageParser(message)


        match msgType:
            case 0:
                break # TODO

            case 1:
                break # TODO

            case 2:
                break # TODO

            case 3:
                break # TODO

            case 4:
                break # TODO

            case 5:
                peerBitfield = bitFieldParser(data)
                wantedFromSpecificPeer = bitFieldWants(bitfield, peerBitfield, numPieces)

                # print(wantedFromSpecificPeer)

                # if receives bitfield 
                # also send a bitfield back as server -> TODO NEXT

            case 6:
                break # TODO

            case 7:
                break # TODO
        

# First one to write should be Bitfield as its sent right away
# converts bitfield into nonencoded string and then creates the full message via messageCreator
# returns full message to send
# def bitFieldCreator(bitList) -> str:
#     nonEncodedString = ""

#     for i in range(bitList.bit_count()):
#         nonEncodedString = nonEncodedString + str(get_bit(bitlist, i))

#     return messageCreator("bitfield", nonEncodedString)

# helper method
# def get_bit(bitlist, index):
    # shifts bitlist by index to the right and returns right most bit (in short gives bit at index)
    # return (bitlist >> index) & 1

# FINALLLLY GOT IT INTO HEX, WOW
def bitFieldCreator(bitList, length) -> str:
    byte = bitList.to_bytes((length + 7) // 8)
    hexString = byte.hex().upper()
    return messageCreator("bitfield", hexString)

# reads string hex message and converts it back into a bitlist for comparing with its own
def bitFieldParser(decodedRawData) -> int:
    bits = int(str(decodedRawData), 16)
    return bits

# compares self bitfield with peer bitfield... returns bitfield (1s is wanted piece and 0 is unwanted)
def bitFieldWants(selfBitList, bitlist, length) -> int:
    buildBitString = ""

    selfBitList = format(selfBitList, 'b').rjust(length, '0')
    bitlist = format(bitlist, 'b').rjust(length, '0')

    # print(selfBitList, bitlist)

    for i in range(length):
        # print("build", selfBitList[i], bitlist[i])
        if selfBitList[i] == '0' and bitlist[i] == '1':
            buildBitString = buildBitString + '1'
            # print("build 1")
        else: 
            buildBitString = buildBitString + '0'
            # print("build 0")

    # print(buildBitString)

    return int(buildBitString)

def chokeCreator():
    return messageCreator("choke", "")

def unchokeCreator():
    return messageCreator("unchoke", "")

def interestedCreator():
    return messageCreator("interested", "")

def notInterestedCreator():
    return messageCreator("not interested", "")

def haveCreator():
    # TODO
    return 0

def requestCreator():
    # TODO
    return 0

def pieceCreator():
    # TODO
    return 0

# hidden function only called by others... ^^ BLANKcreator() etc
# takes in type of message and the rawData 
# returns full message to send
# (need to create a function that creates rawData for each message)
    # Each message encoding will be different or at least to some degree. IE. bitfield needs to be turned into a string somehow
def messageCreator(messageType, decodedRawData) -> str: 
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
        
    rawData = str(decodedRawData).encode()

    encodedType = str(numericType).encode()
    length = len(rawData) + 1
    encodedMessageLength = str(length).rjust(4, "0").encode()

    return(encodedMessageLength + encodedType + rawData)

# Parses a message into messageType and the prunedRawData
# We will still need to convert it back to normal data at some point because it isn't just a string but some sort of data structure
def messageParser(rawData) -> (int, str):
    messageLength = rawData[:4]
    messageType = rawData[4:5]
    prunedData = rawData[5:]

    return (int(messageType.decode()), prunedData.decode()) # prunedData.decode() is a string

# debugging print binary
def bPrint(num):
    print(format(num, 'b'))

if __name__ == "__main__":
    # TESTING running full process
    peerProcess(int(sys.argv[1]))

    # TESTING bitlist and bitfield creator and parser
    # bitlist = 0b11111001
    # message = bitFieldCreator(bitlist)
    # print(message)
    # bits = bitFieldParser(messageParser(message)[1])
    # print(bits)

    # TESTING choke, unchoke, interested, not interested
    # message = chokeCreator()
    # print(message)

    # TESTING bitfield comparer
    # b1 = 0b11111111
    # b2 = 0b10101011
    # b3 = 0b00000001
    # length = 8

    # bPrint(b1)
    # bPrint(b2)
    # bPrint(b3)

    # print(bitFieldWants(b1, b2, length))
    # print(bitFieldWants(b3, b2, length))
    # print(bitFieldWants(b2, b1, length))

