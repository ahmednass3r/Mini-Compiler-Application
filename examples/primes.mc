// input: 20
int limit;
read(limit);
int n = 2;
while (n <= limit) {
    int d = 2;
    int prime = 1;
    while (d * d <= n && prime == 1) {
        if (n % d == 0) prime = 0;
        d = d + 1;
    }
    if (prime) print(n, "is prime");
    n = n + 1;
}
