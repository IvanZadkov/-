import unittest

from gomoku import Desk,Move,EMPTY,find_win_start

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
            ('XXXX··· ······· ······· ···X··· ······· ······· ·······',
             'E1','X','Победа X: A1 B1 C1 D1 E1'),
            ('······O ······O ······O ···X··O ······· ······· ·······',
             'G5','O','Победа O: G1 G2 G3 G4 G5'),
            ('X······ ·X····· ··X···· ···X··· ······· ······· ·······',
             'E5','X','Победа X: A1 B2 C3 D4 E5'),
            ('····O·· ···O··· ··O···· ·O·X··· ······· ······· ·······',
             'A5','O','Победа O: E1 D2 C3 B4 A5'),
            ('XX·XX·· ······· ······· ···X··· ······· ······· ·······',
             'C1','X','Победа X: A1 B1 C1 D1 E1'),
            ('XXXX··· ······· ······· ···X··· ······· ······· ·······',
             'E1','O',''),
        ]
        desk=Desk(7,5)
        center=desk.S//2
        for field,coord,stone,expected in cases:
            with self.subTest(field=field,coord=coord):
                desk.start()
                desk.board=[list(row) for row in field.split()]
                desk.history.extend(Move(r,c,s) for r,row in enumerate(desk.board)
                                    for c,s in enumerate(row)
                                    if s!=EMPTY and (r,c)!=(center,center))
                desk.move(coord,stone)
                self.assertEqual(desk.messages,[expected] if expected else [])
                coords=' '.join(desk.coord(m) for m in desk.find_win_line())
                self.assertEqual(coords,expected.partition(': ')[2])

if __name__=='__main__':
    unittest.main()
