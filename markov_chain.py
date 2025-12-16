from collections import Counter, defaultdict
import random
import csv

def evil_team_size(n_players: int) -> int:
    if 13 <= n_players <= 15:
        return 4  # demon + 3
    elif 10 <= n_players <= 12:
        return 3  # demon + 2
    elif 7 <= n_players <= 9:
        return 2  # demon + 1
    else:
        raise ValueError("This model is defined for 7..15 players.")

def simulate_game(n_players: int, seed: int):
    """
    Returns a dict with:
      - winner: "evil" or "good"
      - cause:  "demon_executed" | "final_survive" | "all_evil_alive"
      - evil_alive_end: int (how many evil are alive at game end)
      - alive_end: int (how many total are alive at game end)
    """
    rng = random.Random(seed)

    k_evil = evil_team_size(n_players)
    k_good = n_players - k_evil

    # Represent players as roles: 'D' = demon, 'M' = minion, 'G' = good
    # Index 0 = demon, next (k_evil-1) = minions, rest = goods
    roles = ['D'] + ['M'] * (k_evil - 1) + ['G'] * k_good
    alive = list(range(n_players))

    def count_evil(alive_list):
        return sum(1 for i in alive_list if roles[i] in ('D', 'M'))

    def all_alive_are_evil(alive_list):
        return all(roles[i] in ('D', 'M') for i in alive_list)

    # Night 1: no kill

    # Day/Night loop
    while True:
        # Win check: all alive are evil
        if all_alive_are_evil(alive):
            return {
                "winner": "evil",
                "cause": "all_evil_alive",
                "evil_alive_end": len(alive),
                "alive_end": len(alive),
            }

        # If we ever reach 3 alive, we do the final execution (random)
        if len(alive) == 3:
            executed = rng.choice(alive)
            alive.remove(executed)

            if roles[executed] == 'D':
                # Demon executed => good wins
                return {
                    "winner": "good",
                    "cause": "demon_executed",
                    "evil_alive_end": count_evil(alive),
                    "alive_end": len(alive),
                }
            else:
                # Demon survives final execution => evil wins
                return {
                    "winner": "evil",
                    "cause": "final_survive",
                    "evil_alive_end": count_evil(alive),
                    "alive_end": len(alive),
                }

        # Day: execution, unless 4 alive (skip to night)
        if len(alive) != 4:
            executed = rng.choice(alive)
            alive.remove(executed)

            if roles[executed] == 'D':
                return {
                    "winner": "good",
                    "cause": "demon_executed",
                    "evil_alive_end": count_evil(alive),
                    "alive_end": len(alive),
                }

            # After execution, check all-evil condition
            if all_alive_are_evil(alive):
                return {
                    "winner": "evil",
                    "cause": "all_evil_alive",
                    "evil_alive_end": len(alive),
                    "alive_end": len(alive),
                }

        # Night (starting Night 2 and onward): demon kills ONE good, never evil
        good_alive = [i for i in alive if roles[i] == 'G']
        if not good_alive:
            # No good left => all alive are evil (should be caught above, but safe)
            return {
                "winner": "evil",
                "cause": "all_evil_alive",
                "evil_alive_end": len(alive),
                "alive_end": len(alive),
            }

        killed = rng.choice(good_alive)
        alive.remove(killed)

        # After night kill, check all-evil condition (important at the 4->3 skip)
        if all_alive_are_evil(alive):
            return {
                "winner": "evil",
                "cause": "all_evil_alive",
                "evil_alive_end": len(alive),
                "alive_end": len(alive),
            }

def run_monte_carlo(n_sims_per_n=1000000, n_min=7, n_max=15, base_seed=12345):
    """
    Runs sims for each N and returns summary dicts.
    Seeds increase deterministically with (N, sim_index).
    """
    summaries = {}

    for n in range(n_min, n_max + 1):
        wins = Counter()
        causes = Counter()
        evil_alive_end_dist = Counter()

        for sim in range(n_sims_per_n):
            seed = base_seed + n * 100_000 + sim  # increasing and unique per (n, sim)
            result = simulate_game(n, seed)

            wins[result["winner"]] += 1
            causes[result["cause"]] += 1
            evil_alive_end_dist[result["evil_alive_end"]] += 1

        summaries[n] = {
            "n_players": n,
            "evil_team_size": evil_team_size(n),
            "n_sims": n_sims_per_n,
            "evil_win_rate": wins["evil"] / n_sims_per_n,
            "good_win_rate": wins["good"] / n_sims_per_n,
            "win_causes": dict(causes),
            "evil_alive_end_dist": dict(evil_alive_end_dist),
        }

    return summaries

def export_to_csv(summaries, filename="markov_chain_results.csv"):
    """
    Exports the summaries dictionary to a CSV file.
    Flattens nested dictionaries (win_causes and evil_alive_end_dist) into columns.
    """
    # Collect all possible cause types and evil_alive_end values across all summaries
    all_causes = set()
    all_evil_alive_counts = set()
    
    for s in summaries.values():
        all_causes.update(s["win_causes"].keys())
        all_evil_alive_counts.update(s["evil_alive_end_dist"].keys())
    
    all_causes = sorted(all_causes)
    all_evil_alive_counts = sorted(all_evil_alive_counts)
    
    # Create header row
    header = [
        "n_players",
        "evil_team_size",
        "n_sims",
        "evil_win_rate",
        "good_win_rate",
    ]
    # Add cause columns
    header.extend([f"cause_{cause}" for cause in all_causes])
    # Add evil_alive_end distribution columns
    header.extend([f"evil_alive_end_{count}" for count in all_evil_alive_counts])
    
    # Write CSV
    with open(filename, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)
        
        for n in sorted(summaries.keys()):
            s = summaries[n]
            row = [
                s["n_players"],
                s["evil_team_size"],
                s["n_sims"],
                s["evil_win_rate"],
                s["good_win_rate"],
            ]
            # Add cause counts
            for cause in all_causes:
                row.append(s["win_causes"].get(cause, 0))
            # Add evil_alive_end distribution counts
            for count in all_evil_alive_counts:
                row.append(s["evil_alive_end_dist"].get(count, 0))
            
            writer.writerow(row)
    
    print(f"\nData exported to {filename}")

if __name__ == "__main__":
    summaries = run_monte_carlo()

    # Pretty print a compact summary
    for n in range(7, 16):
        s = summaries[n]
        print(
            f"N={n:2d} | evil={s['evil_team_size']} | "
            f"evil_win={s['evil_win_rate']:.3f} | "
            f"causes={s['win_causes']} | "
            f"evil_alive_end_dist={s['evil_alive_end_dist']}"
        )
    
    # Export to CSV
    export_to_csv(summaries)