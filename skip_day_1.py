from functools import lru_cache
from fractions import Fraction
import csv

def evil_team_size(n_players: int) -> int:
    # total evil includes demon
    if 13 <= n_players <= 15:
        return 4  # demon + 3 minions
    elif 10 <= n_players <= 12:
        return 3  # demon + 2 minions
    elif 7 <= n_players <= 9:
        return 2  # demon + 1 minion
    else:
        raise ValueError("Defined for 7..15 only.")

@lru_cache(None)
def f(g: int, m: int) -> Fraction:
    """
    Exact P(evil wins) at start of a day, given:
      - demon alive
      - g goods alive
      - m minions alive
      - executions random among all alive
      - demon kills only good at night
      - if day starts at 4 alive, town skips to night (-> 3 alive)
      - if g==0 (all alive are evil), evil wins immediately
    """
    if g == 0:
        return Fraction(1, 1)

    T = g + m + 1  # +1 for demon

    if T == 3:
        return Fraction(2, 3)

    if T == 4:
        return f(g - 1, m)

    p = Fraction(0, 1)

    # execute minion
    if m > 0:
        p += Fraction(m, T) * f(g - 1, m - 1)

    # execute good
    if g == 1:
        p += Fraction(g, T) * Fraction(1, 1)  # last good executed -> all evil remain
    else:
        p += Fraction(g, T) * f(g - 2, m)

    # execute demon contributes 0, omitted
    return p

def start_state(n: int):
    e = evil_team_size(n)
    g0 = n - e
    m0 = e - 1
    return g0, m0

def compare_execute_vs_skip_day1(n_min=7, n_max=15, export_csv=True):
    results = []  # Store data for export
    
    print("N | (g0,m0) | EvilWin_execute | EvilWin_skipDay1 | GoodWin_execute | GoodWin_skipDay1 | ΔGood(skip-exec)")
    print("-"*106)

    for n in range(n_min, n_max + 1):
        g0, m0 = start_state(n)

        # Execute Day 1:
        evil_exec = f(g0, m0)

        # Skip Day 1 execution:
        # No Night 1 kill, but if you skip Day 1, the next event is Night 2 kill (removes 1 good).
        # So next day starts at (g0-1, m0).
        if g0 >= 1:
            evil_skip = f(g0 - 1, m0)
        else:
            evil_skip = Fraction(1, 1)  # should never happen in your N range

        good_exec = Fraction(1, 1) - evil_exec
        good_skip = Fraction(1, 1) - evil_skip
        delta_good = good_skip - good_exec

        # Store data for export
        results.append({
            'N': n,
            'g0': g0,
            'm0': m0,
            'EvilWin_execute': float(evil_exec),
            'EvilWin_skipDay1': float(evil_skip),
            'GoodWin_execute': float(good_exec),
            'GoodWin_skipDay1': float(good_skip),
            'DeltaGood_skip_exec': float(delta_good),
            'EvilWin_execute_exact': str(evil_exec),
            'EvilWin_skipDay1_exact': str(evil_skip),
        })

        print(
            f"{n:2d} | ({g0:2d},{m0}) | "
            f"{evil_exec} ≈ {float(evil_exec):.6f} | "
            f"{evil_skip} ≈ {float(evil_skip):.6f} | "
            f"{float(good_exec):.6f} | "
            f"{float(good_skip):.6f} | "
            f"{float(delta_good):+.6f}"
        )
    
    # Export to CSV
    if export_csv:
        filename = "skip_day1_comparison.csv"
        with open(filename, 'w', newline='') as csvfile:
            fieldnames = ['N', 'g0', 'm0', 'EvilWin_execute', 'EvilWin_skipDay1', 
                         'GoodWin_execute', 'GoodWin_skipDay1', 'DeltaGood_skip_exec',
                         'EvilWin_execute_exact', 'EvilWin_skipDay1_exact']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print(f"\nData exported to {filename}")

if __name__ == "__main__":
    compare_execute_vs_skip_day1()