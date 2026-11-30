import sys
from socket import *
import time
import threading
import struct
import math
import os
import random

handshakeMessage = "P2PFILESHARINGPROJ".encode()

# need a way to store where all my conncetions are: 
# map(peerId) -> (ip, host)
# map(ip, host) -> clientSocket 
# We can get client socket via just map[map[peerId]]

# these could be unnecessary since im starting new threads... will keep if i need them later.

peerSockets = {}

CHOKE = 0
UNCHOKE = 1
INTERESTED = 2
NOT_INTERESTED = 3
HAVE = 4
BITFIELD = 5
REQUEST = 6
PIECE = 7

S = None

##############################################
# >>>>>>>>>>>>>> SHARED STUFF <<<<<<<<<<<<<< #
##############################################

class PeerState:
    def __init__(self, myId, numPieces, pieceSize, fileSize, fileName, hasFile, k, p, m, totalPeers):
        self.lock = threading.RLock()

        self.myId = myId
        self.numPieces = numPieces
        self.pieceSize = pieceSize
        self.fileSize = fileSize
        self.fileName = fileName
        self.k = k                      
        self.p = p                      
        self.m = m                      
        self.totalPeers = totalPeers

        self.fullMask = (1 << numPieces) - 1
        self.bitfield = 0               
        self.pieces = {}                

        self.neighborBitfield = {}      
        self.neighborInterested = {}    
        self.iAmInterested = {}        
        self.chokedByThem = {}         
        self.iChoke = {}              
        self.requested = {}            
        self.bytesFrom = {}            
        self.sendLocks = {}          

        self.preferred = set()
        self.optimistic = None
        self.completeNeighbors = set()  

        self.dir = "peer_" + str(myId)
        os.makedirs(self.dir, exist_ok=True)

        self.logFile = open("log_peer_" + str(myId) + ".log", "w")
        self.logLock = threading.Lock()

        if hasFile:
            with open(os.path.join(self.dir, fileName), "rb") as f:
                data = f.read()
            for i in range(numPieces):
                self.pieces[i] = data[i * pieceSize:(i + 1) * pieceSize]
            self.bitfield = self.fullMask


def init_state(*args):
    global S
    S = PeerState(*args)


def log(msg):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with S.logLock:
        S.logFile.write("[" + stamp + "]: " + msg + "\n")
        S.logFile.flush()


def send_to(neighborId, data):
    sock = peerSockets.get(neighborId)
    lk = S.sendLocks.get(neighborId)
    if sock is None or lk is None:
        return
    try:
        with lk:
            sock.sendall(data)
    except OSError:
        pass 

##############################################
# >>>>>>>>>>> MAIN PROCESSES <<<<<<<<<<<<<<< #
##############################################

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

    numPieces = math.ceil(fileSize / pieceSize)
    lastPieceSize = fileSize - (numPieces - 1) * pieceSize

    with open("PeerInfo.cfg", "r") as f:
        totalPeers = sum(1 for line in f if line.strip())

    init_state(Id, numPieces, pieceSize, fileSize, fileName, hasFile,
        numPreferredNeighbors, unchokingInterval, optimisticUnchokingInterval, totalPeers)

    # bitfield as an int: bit (numPieces-1-i) is piece i, so piece 0 is the
    # highest bit. bitFieldCreator shifts it so spare bits end up at the end.
    if hasFile:
        bitfield = (1 << numPieces) - 1
    else:
        bitfield = 0

    # need to start creating TCP connections

    fullHandshake = handshakeMessage + bytes(10) + struct.pack(">I", Id)

    # server side TCP connections (being reached out to)
    if not lastPeer:
        serverSocket = socket(AF_INET, SOCK_STREAM)
        serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        serverSocket.bind((host, port))
        serverSocket.listen(10)

        print("host listening") # DEBUGGING TOOL CURRENTLY


    # client side TCP connections (reaching out)
    if not firstPeer:
        for i in range(len(connectToTheseFriends)):
            clientName = connectToTheseFriends[i][1]
            clientPort = connectToTheseFriends[i][2]
            expectedId = int(connectToTheseFriends[i][0])
            clientSocket = socket(AF_INET, SOCK_STREAM)

            try: 
                clientSocket.connect((clientName, int(clientPort)))

                # starting the handshake here
                clientSocket.sendall(fullHandshake)
                reply = recv_exact(clientSocket, 32)
                neighborId = int.from_bytes(reply[28:32], "big")

                if reply[:18] != handshakeMessage or neighborId != expectedId:
                    print("client side: bad handshake from", neighborId, "expected", expectedId)  # DEBUGGING
                    clientSocket.close()
                    continue

                # keep a reference so the socket is never garbage collected
                peerSockets[neighborId] = clientSocket

                log("Peer " + str(Id) + " makes a connection to Peer " + str(neighborId) + ".")

                threading.Thread(target=handle_connection,
                                 args=(clientSocket, neighborId, bitfield, numPieces),
                                 daemon=True).start()

            except OSError as e:
                print("client side: could not connect to", expectedId, e)  # DEBUGGING
                clientSocket.close()

    # connecting to client sockets as a server
    # handling recv messages from other hosts too
    # also needs to house the main logic now? 
    if not lastPeer:
        threading.Thread(target=accept_peers,
                         args=(serverSocket, fullHandshake, bitfield, numPieces),
                         daemon=True).start()

    threading.Thread(target=preferred_loop, daemon=True).start()
    threading.Thread(target=optimistic_loop, daemon=True).start()

# keep the process alive; sleeping (not blocking in accept) lets Ctrl+C work
    try:
        while True:
            time.sleep(1)

            # terminate only when all peers have the final image
            if all_done():
                time.sleep(2)  # let the last 'have' messages flush out
                print("all peers have the complete file, shutting down")
                break
    
    except KeyboardInterrupt:
        print("shutting down")


def accept_peers(serverSocket, fullHandshake, bitfield, numPieces):
    while True:
        connectionSocket, addr = serverSocket.accept()

        threading.Thread(target=handle_peers,
                         args=(connectionSocket, fullHandshake, bitfield, numPieces),
                         daemon=True).start()


def handle_peers(connectionSocket, fullHandshake, bitfield, numPieces):
    try:
        message = recv_exact(connectionSocket, 32)

        if message[:18] != handshakeMessage:
            print("server side: bad handshake header")  # DEBUGGING
            connectionSocket.close()
            return

        neighborId = int.from_bytes(message[28:32], "big")
        connectionSocket.sendall(fullHandshake)

        peerSockets[neighborId] = connectionSocket

        log("Peer " + str(S.myId) + " is connected from Peer " + str(neighborId) + ".")

    except OSError as e:
        print("server side: handshake failed", e)  # DEBUGGING
        connectionSocket.close()
        return

    handle_connection(connectionSocket, neighborId, bitfield, numPieces)

def handle_connection(sock, neighborId, bitfield, numPieces):
    try:
        with S.lock:
            S.neighborBitfield[neighborId] = 0
            S.neighborInterested[neighborId] = False
            S.iAmInterested[neighborId] = None
            S.chokedByThem[neighborId] = True
            S.iChoke[neighborId] = True
            S.requested[neighborId] = None
            S.bytesFrom[neighborId] = 0
            S.sendLocks[neighborId] = threading.Lock()
            sock.sendall(bitFieldCreator(S.bitfield, S.numPieces))

        while True:
            msgType, payload = read_message(sock)

            # these will all need to use with s.lock in the future
            match msgType:
                case 0:  # choke
                    with S.lock:
                        S.chokedByThem[neighborId] = True
                        S.requested[neighborId] = None
                        log("Peer " + str(S.myId) + " is choked by Peer " + str(neighborId) + ".")

                case 1:  # unchoke
                    with S.lock:
                        S.chokedByThem[neighborId] = False
                    log("Peer " + str(S.myId) + " is unchoked by Peer " + str(neighborId) + ".")
                    request_next(neighborId)

                case 2:  # interested
                    with S.lock:
                        S.neighborInterested[neighborId] = True
                    log("Peer " + str(S.myId) + " received the 'interested' message from Peer " + str(neighborId) + ".")

                case 3:  # not interested
                    with S.lock:
                        S.neighborInterested[neighborId] = False
                    log("Peer " + str(S.myId) + " received the 'not interested' message from Peer " + str(neighborId) + ".")

                case 4:  # have
                    pieceIndex = struct.unpack(">I", payload)[0]
                    with S.lock:
                        S.neighborBitfield[neighborId] |= 1 << (S.numPieces - 1 - pieceIndex)
                        if S.neighborBitfield[neighborId] == S.fullMask:
                            S.completeNeighbors.add(neighborId)

                    log("Peer " + str(S.myId) + " received the 'have' message from " + str(neighborId) + " for the piece " + str(pieceIndex) + ".")
                    
                    update_interest(neighborId)
                    request_next(neighborId)

                case 5:  # bitfield
                    peerBitfield = bitFieldParser(payload, numPieces)
                    wantedFromSpecificPeer = bitFieldWants(bitfield, peerBitfield, numPieces)
                    print("bitfield from", neighborId, "wanted:", format(wantedFromSpecificPeer, 'b'))  # DEBUGGING

                    with S.lock:
                        S.neighborBitfield[neighborId] = peerBitfield
                        if peerBitfield == S.fullMask:
                            S.completeNeighbors.add(neighborId)
                    update_interest(neighborId)

                case 6:  # request
                    pieceIndex = struct.unpack(">I", payload)[0]
                    with S.lock:
                        allowed = not S.iChoke[neighborId]
                        data = S.pieces.get(pieceIndex)
                    if allowed and data is not None:
                        send_to(neighborId, pieceCreator(pieceIndex, data))

                case 7:  # piece
                    handle_piece(neighborId, payload)

    except OSError as e:
        # ConnectionError is a subclass of OSError, so a closed neighbor lands here
        print("neighbor", neighborId, "disconnected:", e)  # DEBUGGING

###################################################
# >>>>>>>>>>>> PROTOCOL STUFF <<<<<<<<<<<<<<<<<<< #
###################################################

#TODO write the functions of things needed in the above cases

def handle_piece(neighborId, payload):
    pieceIndex = struct.unpack(">I", payload[:4])[0]
    data = payload[4:]

    isNew = False
    justCompleted = False
    count = 0

    with S.lock:
        S.bytesFrom[neighborId] += len(data)

        if S.requested[neighborId] == pieceIndex:
            S.requested[neighborId] = None

        if pieceIndex not in S.pieces:    # ignore duplicates
            S.pieces[pieceIndex] = data
            S.bitfield |= 1 << (S.numPieces - 1 - pieceIndex)
            isNew = True
            count = len(S.pieces)
            if S.bitfield == S.fullMask:
                justCompleted = True

        neighbors = list(S.neighborBitfield.keys())

    if isNew:
        log("Peer " + str(S.myId) + " has downloaded the piece " + str(pieceIndex) + " from " + str(neighborId) +
            ". Now the number of pieces it has is " + str(count) + ".")

        if justCompleted:
            save_file()
            log("Peer " + str(S.myId) + " has downloaded the complete file.")

        # tell everyone, then re-check who I'm still interested in
        for n in neighbors:
            send_to(n, haveCreator(pieceIndex))
        for n in neighbors:
            update_interest(n)

    request_next(neighborId)

def save_file():
    with S.lock:
        data = b"".join(S.pieces[i] for i in range(S.numPieces))
    with open(os.path.join(S.dir, S.fileName), "wb") as f:
        f.write(data)

def update_interest(neighborId):
    with S.lock:
        wants = bitFieldWants(S.bitfield, S.neighborBitfield[neighborId], S.numPieces)
        interested = (wants != 0)

        if S.iAmInterested[neighborId] == interested:
            return
        S.iAmInterested[neighborId] = interested

    if interested:
        send_to(neighborId, interestedCreator())
    else:
        send_to(neighborId, notInterestedCreator())

def optimistic_loop():
    while True:
        time.sleep(S.m)
        select_optimistic()

def select_optimistic():
    newOne = None
    oldToChoke = None

    with S.lock:
        candidates = [n for n in S.iChoke if S.iChoke[n] and S.neighborInterested[n]]
        if not candidates:
            return

        old = S.optimistic
        newOne = random.choice(candidates)
        S.optimistic = newOne
        S.iChoke[newOne] = False

        if old is not None and old != newOne and old not in S.preferred and not S.iChoke.get(old, True):
            S.iChoke[old] = True
            oldToChoke = old

    log("Peer " + str(S.myId) + " has the optimistically unchoked neighbor " + str(newOne) + ".")

    send_to(newOne, unchokeCreator())
    if oldToChoke is not None:
        send_to(oldToChoke, chokeCreator())

def preferred_loop():
    while True:
        time.sleep(S.p)
        select_preferred()

def select_preferred():
    toUnchoke = []
    toChoke = []

    with S.lock:
        interested = [n for n in S.neighborInterested if S.neighborInterested[n]]

        random.shuffle(interested) # tie-breaker (random tho)
        if S.bitfield != S.fullMask: # best download rate first
            interested.sort(key=lambda n: S.bytesFrom[n], reverse=True)

        chosen = set(interested[:S.k])

        for n in S.bytesFrom: # new interval starts now
            S.bytesFrom[n] = 0

        for n in chosen:
            if S.iChoke[n]:
                S.iChoke[n] = False
                toUnchoke.append(n)

        for n in list(S.iChoke.keys()):
            if (not S.iChoke[n]) and n not in chosen and n != S.optimistic:
                S.iChoke[n] = True
                toChoke.append(n)

        changed = (chosen != S.preferred)
        S.preferred = chosen
        listing = sorted(chosen)

    if changed:
        log("Peer " + str(S.myId) + " has the preferred neighbors " + ",".join(str(n) for n in listing) + ".")

    for n in toUnchoke:
        send_to(n, unchokeCreator())
    for n in toChoke:
        send_to(n, chokeCreator())

def request_next(neighborId):
    with S.lock:
        if S.chokedByThem[neighborId] or S.requested[neighborId] is not None:
            return

        wants = bitFieldWants(S.bitfield, S.neighborBitfield[neighborId], S.numPieces)
        inFlight = {v for v in S.requested.values() if v is not None}
        options = [i for i in bits_to_indices(wants, S.numPieces) if i not in inFlight]

        if not options:
            return

        pieceIndex = random.choice(options)
        S.requested[neighborId] = pieceIndex

    send_to(neighborId, requestCreator(pieceIndex))

def all_done():
    with S.lock:
        return S.bitfield == S.fullMask and len(S.completeNeighbors) >= S.totalPeers - 1

###################################################################
#    >>>>>>>>>>>>>>>>>>   HELPERS BELOW    <<<<<<<<<<<<<<<<<<<    #
###################################################################

# recv() can return fewer bytes than asked for, so keep reading until we have n
def recv_exact(sock, n):
    buffer = b""
    while len(buffer) < n:
        chunk = sock.recv(n - len(buffer))
        if not chunk:
            raise ConnectionError("peer closed connection")
        buffer += chunk
    return buffer

# reads one full message from the socket -> (type as int, payload as bytes)
def read_message(sock):
    length = int.from_bytes(recv_exact(sock, 4), "big")  
    body = recv_exact(sock, length)
    return body[0], body[1:]

# builds a full message to send
def make_msg(msgType, payload=b"") -> bytes:
    return struct.pack(">IB", len(payload) + 1, msgType) + payload


def bitFieldCreator(bitInt, numPieces) -> bytes:
    nbytes = (numPieces + 7) // 8
    shifted = bitInt << (nbytes * 8 - numPieces)
    return make_msg(BITFIELD, shifted.to_bytes(nbytes, "big"))

# reads string hex message and converts it back into a bitlist for comparing with its own
def bitFieldParser(payload, numPieces) -> int:
    nbytes = (numPieces + 7) // 8
    return int.from_bytes(payload, "big") >> (nbytes * 8 - numPieces)

# compares self bitfield with peer bitfield... returns bitfield (1s is wanted piece and 0 is unwanted)
def bitFieldWants(selfBitList, peerBitList, numPieces) -> int:
    return peerBitList & ~selfBitList

def hasPiece(bitInt, index, numPieces) -> bool:
    return (bitInt >> (numPieces - 1 - index)) & 1 == 1

def chokeCreator():
    return make_msg(CHOKE)

def unchokeCreator():
    return make_msg(UNCHOKE)

def interestedCreator():
    return make_msg(INTERESTED)

def notInterestedCreator():
    return make_msg(NOT_INTERESTED)

def haveCreator(pieceIndex):
    return make_msg(HAVE, struct.pack(">I", pieceIndex))

def requestCreator(pieceIndex):
    return make_msg(REQUEST, struct.pack(">I", pieceIndex))

def pieceCreator(pieceIndex, pieceData):
    return make_msg(PIECE, struct.pack(">I", pieceIndex) + pieceData)

def bits_to_indices(bitInt, numPieces):
    return [i for i in range(numPieces) if (bitInt >> (numPieces - 1 - i)) & 1]

# debugging print binary
def bPrint(num):
    print(format(num, 'b'))

if __name__ == "__main__":
    # TESTING running full process
    peerProcess(int(sys.argv[1]))

