from app.analysis import analyze

def test_detects_golgari_counters_and_drain():
    cards = [{"name": "A", "quantity": 4, "color_identity": ["B", "G"], "type_line": "Creature — Elf",
              "oracle_text": "Put a +1/+1 counter on target creature. Each opponent loses 1 life.", "found": True}]
    result = analyze(cards)
    assert result["color_name"] == "Golgari"
    assert result["strategies"][0]["name"] == "Marcadores +1/+1"
    assert result["win_conditions"][0]["name"] == "Dreno"

def test_known_combo_increases_bracket():
    cards = [{"name": name, "quantity": 1, "color_identity": ["U", "B"], "type_line": "", "oracle_text": "", "found": True}
             for name in ("Thassa's Oracle", "Demonic Consultation")]
    result = analyze(cards)
    assert result["combos"]
    assert result["bracket"]["value"] >= 4
