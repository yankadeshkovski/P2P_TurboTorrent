def sandbox():
    bits = 0b11111111
    string = str(bits)
    bytes = bits.to_bytes()
    encodedString = string.encode()
    print(encodedString)
    print(len(encodedString))

    print(bytes)

if __name__ == '__main__':
    sandbox()