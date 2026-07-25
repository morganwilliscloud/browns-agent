"""Real Browns data tools, backed by nflverse (nflreadpy).

Free, no API key, and data is cached locally as parquet after first load —
so these work offline on conference wifi. Data updates nightly in-season
(not real-time; that's what an MCP live-scores server would add).

These are legitimately useful stats tools. The comedy lives in the system
prompt, not in the data layer.
"""

import json

from strands import tool

TEAM = "CLE"


def _nfl():
    import nflreadpy
    return nflreadpy


@tool
def get_season_games(season: int = 2025) -> str:
    """Get every Cleveland Browns game for a season: opponents, scores,
    results, and the final record. Data available from 1999 to present.

    Args:
        season: The NFL season year (e.g., 2025). The 1999 season is the
                franchise's return year — nothing earlier is available.
    """
    nfl = _nfl()
    sched = nfl.load_schedules([season])
    games = sched.filter(
        ((sched["home_team"] == TEAM) | (sched["away_team"] == TEAM))
        & (sched["game_type"] == "REG")
    ).sort("week")

    results, wins, losses, ties = [], 0, 0, 0
    for g in games.iter_rows(named=True):
        home = g["home_team"] == TEAM
        us = g["home_score"] if home else g["away_score"]
        them = g["away_score"] if home else g["home_score"]
        opp = g["away_team"] if home else g["home_team"]
        if us is None:  # not yet played
            results.append({"week": g["week"], "opponent": opp, "result": "scheduled",
                            "date": str(g["gameday"])})
            continue
        outcome = "W" if us > them else ("L" if us < them else "T")
        wins += outcome == "W"
        losses += outcome == "L"
        ties += outcome == "T"
        results.append({
            "week": g["week"], "opponent": opp, "home": home,
            "score": f"CLE {us} - {opp} {them}", "result": outcome,
            "overtime": bool(g["overtime"]),
        })

    return json.dumps({
        "season": season,
        "record": f"{wins}-{losses}" + (f"-{ties}" if ties else ""),
        "games": results,
        "source": "nflverse",
    })


@tool
def get_player_season_stats(player_name: str, season: int = 2025) -> str:
    """Get a player's season stat totals (passing/rushing/receiving/defense).
    Works for any NFL player, not just Browns. Data from 1999 to present.

    Args:
        player_name: Full or partial player name (e.g., "Deshaun Watson", "Chubb")
        season: The NFL season year
    """
    nfl = _nfl()
    stats = nfl.load_player_stats([season])
    df = stats.filter(
        stats["player_display_name"].str.to_lowercase().str.contains(player_name.lower())
        & (stats["season_type"] == "REG")
    )
    if len(df) == 0:
        return json.dumps({"error": f"No stats found for '{player_name}' in {season}"})

    out = []
    for (pid,) , grp in df.group_by("player_id"):
        row = grp.row(0, named=True)
        totals = {
            "player": row["player_display_name"],
            "team": grp["team"].tail(1)[0],
            "position": row["position"],
            "games": len(grp),
        }
        for col, label in [
            ("passing_yards", "pass_yards"), ("passing_tds", "pass_tds"),
            ("passing_interceptions", "interceptions_thrown"),
            ("rushing_yards", "rush_yards"), ("rushing_tds", "rush_tds"),
            ("receptions", "receptions"), ("receiving_yards", "rec_yards"),
            ("receiving_tds", "rec_tds"), ("def_sacks", "sacks"),
            ("def_interceptions", "interceptions_caught"),
        ]:
            if col in grp.columns:
                total = grp[col].sum()
                if total:
                    totals[label] = round(total, 1)
        out.append(totals)

    return json.dumps({"season": season, "players": out[:5], "source": "nflverse"})


@tool
def search_plays(season: int, query: str, week: int | None = None) -> str:
    """Search Cleveland Browns play-by-play data for specific plays.
    Full play descriptions from 1999 to present.

    Args:
        season: The NFL season year
        query: Type of play to find. One of: "touchdowns", "interceptions",
               "fumbles", "sacks", "field_goals", "big_plays" (20+ yard gains),
               or a player last name to find their plays.
        week: Optional week number to narrow the search
    """
    nfl = _nfl()
    pbp = nfl.load_pbp([season])
    df = pbp.filter((pbp["posteam"] == TEAM) | (pbp["defteam"] == TEAM))
    if week is not None:
        df = df.filter(df["week"] == week)

    q = query.lower().strip()
    if "touchdown" in q:
        df = df.filter((df["touchdown"] == 1) & (df["td_team"] == TEAM))
    elif "intercept" in q:
        df = df.filter((df["interception"] == 1) & (df["posteam"] == TEAM))
    elif "fumble" in q:
        df = df.filter((df["fumble_lost"] == 1) & (df["posteam"] == TEAM))
    elif "sack" in q:
        df = df.filter((df["sack"] == 1) & (df["defteam"] == TEAM))
    elif "field_goal" in q or "field goal" in q:
        df = df.filter((df["field_goal_attempt"] == 1) & (df["posteam"] == TEAM))
    elif "big" in q:
        df = df.filter((df["yards_gained"] >= 20) & (df["posteam"] == TEAM))
    else:  # treat as player name search
        df = df.filter(df["desc"].str.to_lowercase().str.contains(q))

    plays = [
        {"week": r["week"], "quarter": r["qtr"], "vs": r["defteam"] if r["posteam"] == TEAM else r["posteam"],
         "play": r["desc"]}
        for r in df.head(12).iter_rows(named=True)
    ]
    return json.dumps({
        "season": season, "query": query, "total_matches": len(df),
        "plays": plays, "source": "nflverse play-by-play",
    })


@tool
def get_draft_picks(season: int = 2026, team: str = TEAM) -> str:
    """Get a team's NFL draft picks for a given year — names, rounds,
    positions, and colleges. Full draft history available.

    Args:
        season: The draft year (e.g., 2026 for the most recent draft)
        team: Team abbreviation (default CLE)
    """
    nfl = _nfl()
    draft = nfl.load_draft_picks()
    picks = draft.filter((draft["season"] == season) & (draft["team"] == team.upper())).sort("pick")
    if len(picks) == 0:
        return json.dumps({"error": f"No draft data for {team} in {season}"})

    out = [
        {"round": r["round"], "pick": r["pick"], "player": r["pfr_player_name"],
         "position": r["position"], "college": r["college"]}
        for r in picks.iter_rows(named=True)
    ]
    return json.dumps({"draft_year": season, "team": team.upper(), "picks": out,
                       "source": "nflverse"})
