from collections import Counter

ORDER = "WUBRG"
COLOR_NAMES = {
    "": "Incolor",
    "W": "Mono White",
    "U": "Mono Blue",
    "B": "Mono Black",
    "R": "Mono Red",
    "G": "Mono Green",
    "WU": "Azorius",
    "UB": "Dimir",
    "BR": "Rakdos",
    "RG": "Gruul",
    "GW": "Selesnya",
    "WB": "Orzhov",
    "UR": "Izzet",
    "BG": "Golgari",
    "RW": "Boros",
    "UG": "Simic",
    "WUB": "Esper",
    "UBR": "Grixis",
    "BRG": "Jund",
    "RGW": "Naya",
    "GWU": "Bant",
    "WBG": "Abzan",
    "URW": "Jeskai",
    "BGU": "Sultai",
    "RWB": "Mardu",
    "GUR": "Temur",
    "WUBRG": "Five Colors",
}

GAME_CHANGERS = {
    n.casefold()
    for n in (
        "Ad Nauseam",
        "Ancient Tomb",
        "Aura Shards",
        "Biorhythm",
        "Bolas's Citadel",
        "Braids, Cabal Minion",
        "Chrome Mox",
        "Coalition Victory",
        "Consecrated Sphinx",
        "Crop Rotation",
        "Cyclonic Rift",
        "Demonic Tutor",
        "Enlightened Tutor",
        "Farewell",
        "Field of the Dead",
        "Fierce Guardianship",
        "Force of Will",
        "Gaea's Cradle",
        "Gamble",
        "Gifts Ungiven",
        "Glacial Chasm",
        "Grand Arbiter Augustin IV",
        "Grim Monolith",
        "Humility",
        "Imperial Seal",
        "Intuition",
        "Jeska's Will",
        "Lion's Eye Diamond",
        "Mana Vault",
        "Mishra's Workshop",
        "Mox Diamond",
        "Mystical Tutor",
        "Narset, Parter of Veils",
        "Natural Order",
        "Necropotence",
        "Notion Thief",
        "Opposition Agent",
        "Orcish Bowmasters",
        "Panoptic Mirror",
        "Rhystic Study",
        "Seedborn Muse",
        "Serra's Sanctum",
        "Smothering Tithe",
        "Survival of the Fittest",
        "Teferi's Protection",
        "Tergrid, God of Fright",
        "The One Ring",
        "The Tabernacle at Pendrell Vale",
        "Thassa's Oracle",
        "Underworld Breach",
        "Vampiric Tutor",
        "Worldly Tutor",
    )
}
FAST_MANA = {
    n.casefold()
    for n in (
        "Sol Ring",
        "Mana Crypt",
        "Mana Vault",
        "Chrome Mox",
        "Mox Diamond",
        "Lotus Petal",
        "Jeweled Lotus",
    )
}
LAND_DENIAL = {
    n.casefold()
    for n in (
        "Armageddon",
        "Ruination",
        "Sunder",
        "Winter Orb",
        "Blood Moon",
        "Ravages of War",
    )
}
COMBOS = [
    (
        {"thassa's oracle", "demonic consultation"},
        "Vitória esvaziando o próprio grimório",
    ),
    ({"thassa's oracle", "tainted pact"}, "Vitória esvaziando o próprio grimório"),
    ({"exquisite blood", "sanguine bond"}, "Dreno de vida infinito"),
    ({"exquisite blood", "vito, thorn of the dusk rose"}, "Dreno de vida infinito"),
    (
        {"kiki-jiki, mirror breaker", "zealous conscripts"},
        "Criaturas com ímpeto infinitas",
    ),
    ({"heliod, sun-crowned", "walking ballista"}, "Dano infinito"),
    ({"mikaeus, the unhallowed", "triskelion"}, "Dano infinito"),
    ({"deadeye navigator", "peregrine drake"}, "Mana infinita"),
]
STRATEGIES = {
    "Marcadores +1/+1": ("+1/+1 counter", "proliferate", "modified creature"),
    "Tokens / go-wide": ("creature token", "tokens you control"),
    "Aristocrats / sacrifício": (
        "sacrifice a creature",
        "whenever another creature dies",
        "dies,",
    ),
    "Lifegain / drain": ("you gain life", "each opponent loses"),
    "Mill": ("mills", "mill cards", "library into their graveyard"),
    "Self-mill / cemitério": (
        "your library into your graveyard",
        "from your graveyard",
    ),
    "Spellslinger": ("instant or sorcery", "noncreature spell"),
    "Voltron": ("equipped creature", "enchanted creature", "commander you control"),
    "Burn / dano em todos": ("damage to each opponent", "damage to any target"),
    "Controle": ("counter target", "destroy target", "exile target", "return target"),
}
WIN_PATTERNS = {
    "Vitória alternativa": ("you win the game", "opponent loses the game"),
    "Mill": ("mills", "mill cards"),
    "Dreno": ("each opponent loses",),
    "Combate": (
        "double strike",
        "trample",
        "can't be blocked",
        "creatures you control get",
    ),
    "Burn": ("damage to each opponent",),
}


def analyze(cards: list[dict], intent: str = "casual") -> dict:
    names = {c["name"].casefold() for c in cards}
    texts = [(c.get("oracle_text") or "").casefold() for c in cards]
    identity = {color for c in cards for color in (c.get("color_identity") or [])}
    key = "".join(c for c in ORDER if c in identity)
    color_name = COLOR_NAMES.get(
        key, "Quatro cores" if len(identity) == 4 else "Multicolor"
    )
    scores, evidence = Counter(), {}
    for card, text in zip(cards, texts):
        for label, patterns in STRATEGIES.items():
            if any(pattern in text for pattern in patterns):
                scores[label] += card.get("quantity", 1)
                evidence.setdefault(label, []).append(card["name"])
    strategies = [
        {"name": n, "score": s, "evidence": evidence[n][:5]}
        for n, s in scores.most_common(3)
    ]
    wins = []
    for label, patterns in WIN_PATTERNS.items():
        matched = [
            c["name"]
            for c, text in zip(cards, texts)
            if any(p in text for p in patterns)
        ]
        if matched:
            wins.append({"name": label, "support": len(matched), "cards": matched[:5]})
    combos = [
        {"cards": sorted(parts), "result": result, "size": len(parts), "infinite": True}
        for parts, result in COMBOS
        if parts <= names
    ]
    changers, fast, denial = (
        sorted(names & GAME_CHANGERS),
        sorted(names & FAST_MANA),
        sorted(names & LAND_DENIAL),
    )
    if intent == "cedh":
        bracket, confidence = 5, 92
    elif len(changers) > 3 or combos or denial or len(fast) >= 3:
        bracket, confidence = 4, 84
    elif changers or (scores and scores.most_common(1)[0][1] >= 8):
        bracket, confidence = 3, 76
    elif intent == "fun":
        bracket, confidence = 1, 72
    else:
        bracket, confidence = 2, 70
    tribes = Counter()
    for card in cards:
        line = card.get("type_line") or ""
        if "Creature" in line and "—" in line:
            tribes.update(line.split("—", 1)[1].strip().split())
    warnings = []
    unknown = sum(1 for c in cards if not c.get("found"))
    if unknown:
        warnings.append(f"{unknown} carta(s) ainda sem dados no catálogo local.")
    if not wins and not combos:
        warnings.append("Nenhuma win condition clara foi identificada.")
    if len(cards) < 10:
        warnings.append("A amostra ainda é pequena; a análise pode mudar bastante.")
    return {
        "color_identity": sorted(identity, key=ORDER.index),
        "color_name": color_name,
        "tribes": [
            {"name": n, "count": count}
            for n, count in tribes.most_common(3)
            if count >= 3
        ],
        "strategies": strategies,
        "win_conditions": wins,
        "combos": combos,
        "bracket": {
            "value": bracket,
            "confidence": confidence,
            "game_changers": changers,
            "fast_mana": fast,
            "mass_land_denial": denial,
            "explanation": f"{len(changers)} Game Changer(s), {len(combos)} combo(s) conhecido(s) e intenção '{intent}'.",
        },
        "warnings": warnings,
        "disclaimer": "Sugestão automática: bracket também depende da intenção e da conversa pré-jogo.",
    }
