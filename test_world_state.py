import unittest
from world_state import CanonError, apply_scene, load_world
 
 
class TestWorldState(unittest.TestCase):
    def test_valid_scene_advances_world(self):
        state = load_world("worlds/citadel_demo.json")
        next_state = apply_scene(
            state,
            [
                {"type": "move", "actor": "aldric", "to": "port"},
                {
                    "type": "transfer_item",
                    "item": "seal",
                    "from_actor": "aldric",
                    "to_actor": "mira",
                },
            ],
        )
        self.assertEqual(next_state["step"], 2)
        self.assertEqual(next_state["characters"]["aldric"]["location"], "port")
        self.assertEqual(next_state["items"]["seal"]["owner"], "mira")
        self.assertEqual(state["step"], 0)
 
    def test_disconnected_location_raises_canon_error(self):
        state = load_world("worlds/citadel_demo.json")
        # Из цитадели нельзя попасть сразу в склеп минуя порт
        with self.assertRaises(CanonError):
            apply_scene(state, [{"type": "move", "actor": "aldric", "to": "crypt"}])
 
    def test_pick_up_item_works_and_validates_location(self):
        state = load_world("worlds/citadel_demo.json")
        # Мира пытается подобрать кинжал из склепа, находясь в порту -> ошибка
        with self.assertRaises(CanonError):
            apply_scene(
                state,
                [{"type": "pick_up_item", "actor": "mira", "item": "ancient_dagger"}],
            )
 
        # Переходит в склеп и подбирает кинжал -> успех
        next_state = apply_scene(
            state,
            [
                {"type": "move", "actor": "mira", "to": "crypt"},
                {"type": "pick_up_item", "actor": "mira", "item": "ancient_dagger"},
            ],
        )
        self.assertEqual(next_state["items"]["ancient_dagger"]["owner"], "mira")
        self.assertIsNone(next_state["items"]["ancient_dagger"]["location"])
 
    def test_share_fact_enforces_epistemic_logic(self):
        state = load_world("worlds/citadel_demo.json")
        # Нельзя рассказать тайну, которую персонаж сам не знает
        with self.assertRaises(CanonError):
            apply_scene(
                state,
                [
                    {"type": "move", "actor": "aldric", "to": "port"},
                    {
                        "type": "share_fact",
                        "from_actor": "aldric",
                        "to_actor": "mira",
                        "fact": "smugglers_in_crypt",
                    },
                ],
            )
 
        # Олдрик приходит в порт и делится своим секретом с Мирой -> успех
        next_state = apply_scene(
            state,
            [
                {"type": "move", "actor": "aldric", "to": "port"},
                {
                    "type": "share_fact",
                    "from_actor": "aldric",
                    "to_actor": "mira",
                    "fact": "seal_is_cursed",
                },
            ],
        )
        self.assertIn("seal_is_cursed", next_state["characters"]["mira"]["known_facts"])
 
    def test_failed_scene_rolls_back_completely(self):
        state = load_world("worlds/citadel_demo.json")
        with self.assertRaises(CanonError):
            apply_scene(
                state,
                [
                    {"type": "move", "actor": "aldric", "to": "port"},
                    {"type": "kill", "actor": "aldric", "target": "mira"},
                    {"type": "move", "actor": "mira", "to": "crypt"},
                ],
            )
        self.assertEqual(state["step"], 0)
        self.assertEqual(state["characters"]["aldric"]["location"], "citadel")
        self.assertEqual(state["characters"]["mira"]["status"], "alive")
 
    def test_unowned_item_cannot_be_transferred(self):
        state = load_world("worlds/citadel_demo.json")
        state["items"]["seal"] = {"owner": None, "location": "citadel"}
        with self.assertRaises(CanonError):
            apply_scene(
                state,
                [
                    {
                        "type": "transfer_item",
                        "item": "seal",
                        "from_actor": "aldric",
                        "to_actor": "mira",
                    }
                ],
            )
 
 
if __name__ == "__main__":
    unittest.main()
 