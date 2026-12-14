// Factorial of a number using a while loop
// input: 5
int n;
read(n);
int fact = 1;
int i = 1;
while (i <= n) {
    fact = fact * i;
    i = i + 1;
}
print("Factorial of", n, "is", fact);
