"""Example programs shown in the GUI: name -> (source code, input values)."""

EXAMPLES = {
    "Factorial (while loop)": (
        """// Factorial of a number using a while loop
int n;
read(n);
int fact = 1;
int i = 1;
while (i <= n) {
    fact = fact * i;
    i = i + 1;
}
print("Factorial of", n, "is", fact);
""",
        "5",
    ),
    "Even or odd (if-else)": (
        """int x;
read(x);
if (x % 2 == 0) {
    print(x, "is even");
} else {
    print(x, "is odd");
}
""",
        "7",
    ),
    "Sum and average (float)": (
        """int count;
read(count);
int i = 0;
float sum = 0.0;
int value;
while (i < count) {
    read(value);
    sum = sum + value;
    i = i + 1;
}
float avg = sum / count;
print("Sum =", sum);
print("Average =", avg);
""",
        "4 10 20 30 45",
    ),
    "Prime numbers (nested loops)": (
        """int limit;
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
""",
        "20",
    ),
    "Optimization demo": (
        """int n;
read(n);
int a = 4;
int b = a * 2;
int c = (n + b) * 3;
int d = (n + b) * 3 + 10;
int unused = 7 - 3;
int debug = 0;
if (debug == 1) {
    print("debug mode");
}
print("c =", c, "d =", d);
""",
        "2",
    ),
    "Scopes (blocks)": (
        """int x = 10;
{
    int x = 5;
    print("inner x =", x);
}
print("outer x =", x);
""",
        "",
    ),
    "Error: lexical": (
        """int a = 5;
int b = a @ 2;
print(b);
""",
        "",
    ),
    "Error: syntax": (
        """int a = 5;
if (a > 2 {
    print(a);
}
""",
        "",
    ),
    "Error: semantic": (
        """int a = 5;
float y = a + 2.5;
int a = 3;
int z = y * 2;
{
    int k = 1;
}
k = 4;
total = a + 1;
""",
        "",
    ),
}
