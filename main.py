def greeting():
    print("Hi there")


def _arctan_inv(x: int, scale: int) -> int:
    """Return arctan(1/x) * scale using integer arithmetic (Taylor series)."""
    total = term = scale // x
    x_squared = x * x
    n = 1
    sign = -1
    while term:
        term //= x_squared
        n += 2
        total += sign * (term // n)
        sign = -sign
    return total


def calculate_pi(digits: int = 5) -> float:
    """Calculate pi rounded to `digits` decimal places (default 5 -> 3.14159).

    Uses Machin's formula: pi = 16*arctan(1/5) - 4*arctan(1/239),
    computed with integer arithmetic plus guard digits so the final
    rounding is accurate.
    """
    if digits < 0:
        raise ValueError("digits must be non-negative")

    guard = 10
    scale = 10 ** (digits + guard)
    pi_scaled = 16 * _arctan_inv(5, scale) - 4 * _arctan_inv(239, scale)

    # Round half up from the guard digits down to the requested precision.
    divisor = 10**guard
    rounded = (pi_scaled + divisor // 2) // divisor
    return rounded / 10**digits


if __name__ == "__main__":
    print(calculate_pi(5))
