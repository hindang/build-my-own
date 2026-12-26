def is_prime(n):
    if n < 2:
        return False
    for d in range(2, int(n ** 0.5) + 1):           # slow on purpose: it checks every number up to n
        if n % d == 0:
            return False
    return True


def count_primes(limit):
    return sum(1 for n in range(limit) if is_prime(n))


def build_text(n):
    text = ""
    for i in range(n):
        text += str(i) + ","
    return text


def main():
    print("primes below 12000:", count_primes(12000))
    print("text length:", len(build_text(100000)))


main()
