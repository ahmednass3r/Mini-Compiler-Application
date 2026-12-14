// input: 4 10 20 30 45
int count;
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
