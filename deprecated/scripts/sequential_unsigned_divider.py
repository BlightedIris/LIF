def divide(num, den):
    remainder_acc = 0
    quotient_acc = 0
    num_shift = num

    for i in range(len(bin(num)[2:])):
        remainder_trial = remainder_acc << 1 | (num_shift >> (len(bin(num)[2:])-1) & 0b1)

        if remainder_trial >= den:
            remainder_acc = remainder_trial - den
            quotient_acc = (quotient_acc << 1) | 0b1
        else:
            remainder_acc = remainder_trial
            quotient_acc = (quotient_acc << 1) | 0b0

        num_shift = num_shift << 1

    print(f"NUM {num}\nDEN {den}\nQUO {quotient_acc}\nREM {remainder_acc}")
    if (den*quotient_acc+remainder_acc != num):
        raise Exception

for den in range (1,1000):
    for num in range (den, 1000+den):
        divide(num, den)