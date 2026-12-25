def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def main():
    total = 0
    for k in range(1, 4):
        total += factorial(k)
    print("total =", total)
    return total


main()
