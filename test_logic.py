import unittest
from main import random_fleet, FLEET, SIZE, can_place, empty_board

class BattleshipLogicTests(unittest.TestCase):
    def test_random_fleet_contains_all_20_decks(self):
        for _ in range(100):
            board, ships = random_fleet()
            self.assertEqual(len(ships), 10)
            self.assertEqual(sum(len(cells) for cells in ships.values()), sum(FLEET))
            self.assertEqual(sum(cell is not None for row in board for cell in row), sum(FLEET))

    def test_ship_cannot_be_placed_outside_board(self):
        board = empty_board()
        self.assertFalse(can_place(board, 8, 8, 4, True))
        self.assertFalse(can_place(board, 8, 8, 4, False))

    def test_ships_cannot_touch(self):
        board = empty_board()
        board[4][4] = 1
        self.assertFalse(can_place(board, 5, 5, 1, True))
        self.assertFalse(can_place(board, 4, 5, 1, True))

if __name__ == '__main__':
    unittest.main()
