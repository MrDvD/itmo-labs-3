class Functions:
    def __init__(self, N: int):
        self.N = N
        self.max_val = (1 << N) - 1
        self.byte_len = (N + 7) // 8

    def sqrt(self, x: bytes) -> bytes:
        val_x = int.from_bytes(x, "big", signed=False)
        m = 1 << (self.N - 2)
        y = 0
        while m != 0:
            b = (y << 1) | m
            y >>= 1
            if val_x >= b:
                val_x = int.from_bytes(
                    self.sub(val_x.to_bytes(self.byte_len, "big"), b.to_bytes(self.byte_len, "big")), 
                    "big"
                )
                y |= m
            m >>= 2
        return y.to_bytes(self.byte_len, "big")

    def sub(self, a: bytes, b: bytes) -> bytes:
        val_a = int.from_bytes(a, "big", signed=False)
        val_b = int.from_bytes(b, "big", signed=False)
        res = (val_a - val_b) & self.max_val
        return res.to_bytes(self.byte_len, "big")

    def cbrt(self, x: bytes) -> bytes:
        val_x = int.from_bytes(x, "big", signed=False)
        y = 0
        s = self.N - 1
        while s > -3:
            y <<= 1
            three_bytes = (3).to_bytes(self.byte_len, "big")
            y_bytes = y.to_bytes(self.byte_len, "big")
            
            term1 = int.from_bytes(self.multiply(three_bytes, y_bytes), "big")
            term2 = y + 1
            mult_res = term1 * term2
            b_val = (mult_res + 1) << s
            
            b_bytes = (b_val & self.max_val).to_bytes(self.byte_len, "big")
            
            if val_x >= int.from_bytes(b_bytes, "big"):
                val_x = int.from_bytes(self.sub(val_x.to_bytes(self.byte_len, "big"), b_bytes), "big")
                y += 1
            s -= 3
        return y.to_bytes(self.byte_len, "big")

    def add(self, x: bytes, y: bytes) -> bytes:
        val_x = int.from_bytes(x, "big")
        val_y = int.from_bytes(y, "big")
        result = val_x + val_y
        if result > self.max_val:
            raise ValueError()
        return result.to_bytes(self.byte_len, "big")

    def multiply(self, a: bytes, b: bytes) -> bytes:
        val_a = int.from_bytes(a, "big")
        val_b = int.from_bytes(b, "big")
        part_res = 0
        for ctr in range(self.N - 1):
            if (val_b >> ctr) & 1:
                part_res += (val_a << ctr)
        if part_res > self.max_val:
            raise ValueError()
        return part_res.to_bytes(self.byte_len, "big")

    def f(self, a: bytes, b: bytes) -> bytes:
        return self.add(self.cbrt(a), self.sqrt(b))