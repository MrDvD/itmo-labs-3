class Functions:
    def __init__(self, N: int):
        self.N = N
        self.max_val = (1 << N) - 1
        self.byte_len = (N + 7) // 8

    def shlt(self, x: bytes, n: bytes, byte_len: int) -> bytes:
        val_x = int.from_bytes(x, "big", signed=False)
        shifted_val = (val_x << int.from_bytes(n, "big", signed=False)) & (1 << (byte_len * 8)) - 1
        return shifted_val.to_bytes(byte_len, "big")

    def shr(self, x: bytes, n: bytes, byte_len: int) -> bytes:
        val_x = int.from_bytes(x, "big", signed=False)
        shifted_val = val_x >> int.from_bytes(n, "big", signed=False)
        return shifted_val.to_bytes(byte_len, "big")

    def sqrt(self, x: bytes) -> bytes:
        m = self.shlt(b"\x01", (self.N - 2).to_bytes(self.byte_len, "big", signed=False), self.byte_len)
        y = b"\x00" * self.byte_len
        while self.cmp(m, b"\x00" * self.byte_len) != 0:
            b = self.lor(y, m)
            y = self.shr(y, b"\x01", self.byte_len)
            if self.cmp(x, b) >= 0:
                x = self.sub(x, b)
                y = self.lor(y, m)
            m = self.shr(m, b"\x02", self.byte_len)
        return y

    def cmp(self, a: bytes, b: bytes) -> int:
        val_a = int.from_bytes(a, "big", signed=False)
        val_b = int.from_bytes(b, "big", signed=False)
        if val_a < val_b:
            return -1
        elif val_a > val_b:
            return 1
        else:
            return 0

    def land(self, a: bytes, b: bytes) -> bytes:
        val_a = int.from_bytes(a, "big", signed=False)
        val_b = int.from_bytes(b, "big", signed=False)
        res = val_a & val_b
        return res.to_bytes(self.byte_len, "big")

    def lor(self, a: bytes, b: bytes) -> bytes:
        val_a = int.from_bytes(a, "big", signed=False)
        val_b = int.from_bytes(b, "big", signed=False)
        res = val_a | val_b
        return res.to_bytes(self.byte_len, "big")

    def sub(self, a: bytes, b: bytes) -> bytes:
        val_a = int.from_bytes(a, "big", signed=False)
        val_b = int.from_bytes(b, "big", signed=False)
        res = (val_a - val_b) & self.max_val
        return res.to_bytes(self.byte_len, "big")

    def bin_cbrt(self, n: int) -> int:
        if n < 0:
            return -self.bin_cbrt(-n)
        if n == 0:
            return 0
            
        low, high = 1, n
        while low <= high:
            mid = (low + high) // 2
            cube = mid * mid * mid
            if cube == n:
                return mid
            elif cube < n:
                low = mid + 1
            else:
                high = mid - 1
        return high

    def cbrt(self, x: bytes) -> bytes:
        y = b"\x00" * self.byte_len
        init_s = self.sub(self.N.to_bytes(self.byte_len, "big", signed=False), b"\x01")
        s = init_s
        while self.cmp(s, init_s) <= 0:
            y = self.shlt(y, b"\x01", self.byte_len)
            term1 = self.multiply(b"\x03", y)
            term2 = self.add(y, b'\x01')
            mult_res = self.multiply(term1, term2)
            b = self.shlt(self.add(mult_res, b'\x01'), s, self.byte_len * 2)
            
            if self.cmp(x, b) >= 0:
                x = self.sub(x, b)
                y = self.add(y, b'\x01')
            s = self.sub(s, b'\x03')
        return y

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
        if part_res > 2 ** (2 * self.N) - 1:
            raise ValueError()
        return part_res.to_bytes(self.byte_len * 2, "big")

    def f(self, a: bytes, b: bytes) -> bytes:
        return self.add(self.cbrt(a), self.sqrt(b))