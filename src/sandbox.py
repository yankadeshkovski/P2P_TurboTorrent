def sandbox():
    for i in range(8):
        print(str(i).encode())
        print(len(str(i).encode()))

if __name__ == '__main__':
    sandbox()