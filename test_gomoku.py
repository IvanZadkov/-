import tempfile
import unittest
from pathlib import Path

from gomoku import Desk,Move,find_win_start

class TestLogic(unittest.TestCase):
    def test_logic_1(self):
        cases=[
            (4,' X·XXXX·X',True),
            (5,' X·XXXX·X',False),
            (5,'·XOOOOOX·',True),
            (5,'····OOOOXXXXX',True),
            (3,'XXX',True),
            (3,'OOO',True),
            (3,'XXOXX',False),
            (4,'OO·OO',False),
            (5,'XXXXXX',True),
            (5,'OOOO',False),
        ]
        for w,line,expected in cases:
            with self.subTest(line=line,w=w):
                self.assertEqual(find_win_start(line,w)!=-1,expected)

    def test_logic_2(self):
        cases=[
            ('A1 B1 C1 D1','X','E1','X','A1 B1 C1 D1 E1'),
            ('I1 I2 I3 I4','O','I5','O','I1 I2 I3 I4 I5'),
            ('A2 B3 C4 D5','X','E6','X','A2 B3 C4 D5 E6'),
            ('E1 D2 C3 B4','O','A5','O','E1 D2 C3 B4 A5'),
            ('A1 B1 D1 E1','X','C1','X','A1 B1 C1 D1 E1'),
            ('A1 B1 C1 D1','X','E1','O',''),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder) / 'position.json'
            for initial,stone,coord,new_stone,expected in cases:
                with self.subTest(initial=initial,coord=coord):
                    desk=Desk(9,5)
                    for cell in initial.split():
                        desk.move(cell,stone)
                    desk.save(path)
                    desk=Desk.load(path)
                    self.assertEqual(desk.find_win_line(),[])
                    desk.move(coord,new_stone)
                    moves=[]
                    for cell in expected.split():
                        row,col=desk.parse_coord(cell)
                        moves.append(Move(row,col,new_stone))
                    self.assertEqual(desk.find_win_line(),moves)
                    message=f'Победа {new_stone}: {expected}' if expected else ''
                    self.assertEqual(desk.victory_message(),message)

if __name__=='__main__':
    unittest.main()
