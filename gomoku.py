"""
Команды:
q-выход
sq-сохранить и выйти
?-справка
=-новая игра
-:отмена хода
-N-отмена N ходов
b2-ход в B2
c3 x-поставить X в C3 (или O)
s имя-сохранить
l имя-загрузить
l-список сохранений
"""

import argparse
import json
import sys
from pathlib import Path
from string import ascii_uppercase
from typing import NamedTuple

EMPTY=chr(183)
AUTOSAVE=Path('.gomoku_autosave.json')
DIRECTIONS=((0,1),(1,0),(1,1),(1,-1))
HELP=__doc__.strip()

class Move(NamedTuple):
    row: int
    col: int
    stone: str

def find_win_start(line,w):
    x=line.find('X' * w)
    o=line.find('O' * w)
    if x==-1:
        return o
    if o==-1:
        return x
    return min(x,o)

def save_path(name):
    if not name:
        raise ValueError('Введи имя файла.')
    if not name.lower().endswith('.json'):
        name+='.json'
    path=Path(name)
    if path.resolve()==AUTOSAVE.resolve():
        raise ValueError('Имя занято.')
    return path

class Desk:
    def __init__(self,size=15,w=5):
        if type(size) is not int or size not in range(3,26,2):
            raise ValueError('Размер поля-нечетное число от 3 до 25.')
        if type(w) is not int or not 3<=w<=5:
            raise ValueError('Длина цепи-от 3 до 5.')
        self.size=size
        self.w=w
        self.start()

    def start(self):
        self.board=[[EMPTY] * self.size for _ in range(self.size)]
        center=self.size // 2
        self.board[center][center]='X'
        self.history=[Move(center,center,'X')]
        self.win_line=[]

    def next_stone(self):
        if self.history[-1].stone=='X':
            return 'O'
        return 'X'

    def inside(self,row,col):
        return 0<=row < self.size and 0<=col < self.size

    def parse_coord(self,coord):
        letter=coord[:1].upper()
        number=coord[1:]
        if letter not in tuple(ascii_uppercase) or not number.isdecimal():
            raise ValueError('Введи координаты (B2).')
        row=int(number) - 1
        col=ascii_uppercase.index(letter)
        if not self.inside(row,col):
            raise ValueError('За границами поля.')
        return row,col

    def coord(self,move):
        return f'{ascii_uppercase[move.col]}{move.row + 1}'

    def show(self):
        letters='   ' + ' '.join(ascii_uppercase[:self.size])
        rows=[]
        for r in range(self.size - 1,-1,-1):
            cells=' '.join(self.board[r])
            rows.append(f'{r + 1:2} {cells} {r + 1:2}')
        print(letters)
        print('\n'.join(rows))
        print(letters)

    def move(self,coord,stone=None):
        row,col=self.parse_coord(coord)
        if stone is None:
            stone=self.next_stone()
        else:
            stone=stone.upper()
        if stone not in ('X','O'):
            raise ValueError('Нужен X или O.')
        if self.board[row][col]!=EMPTY:
            raise ValueError('Клетка занята.')
        move=Move(row,col,stone)
        self.board[row][col]=stone
        self.history.append(move)
        self.win_line=self.find_win_line()
        return move

    def undo(self,count=1):
        if count < 1:
            raise ValueError('Число ходов должно быть больше 0.')
        for _ in range(min(count,len(self.history) - 1)):
            move=self.history.pop()
            self.board[move.row][move.col]=EMPTY
            if move in self.win_line:
                self.win_line=[]

    def find_win_line(self):
        if self.win_line:
            return self.win_line
        last=self.history[-1]
        for dr,dc in DIRECTIONS:
            line=[]
            for i in range(1 - self.w,self.w):
                row,col=last.row + dr * i,last.col + dc * i
                if self.inside(row,col):
                    line.append(Move(row,col,self.board[row][col]))
            symbols=''.join(move.stone for move in line)
            start=find_win_start(symbols,self.w)
            if start!=-1:
                return line[start:start + self.w]
        return []

    def victory_message(self):
        if not self.win_line:
            return ''
        coords=' '.join(self.coord(move) for move in self.win_line)
        return f'Победа {self.win_line[0].stone}: {coords}'

    def save(self,path):
        data={'size': self.size,'w': self.w,'board': self.board,
                'history': self.history,'next_stone': self.next_stone()}
        Path(path).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')

    @staticmethod
    def load(path):
        try:
            data=json.loads(Path(path).read_text(encoding='utf-8'))
            desk=Desk(data['size'],data['w'])
            history=data['history']
            if history[:1]!=[list(desk.history[0])]:
                raise ValueError('Нет X в центре.')
            for row,col,stone in history[1:]:
                if type(row) is not int or type(col) is not int or not desk.inside(row,col):
                    raise ValueError('Ошибка координат в файле.')
                if not isinstance(stone,str):
                    raise ValueError('Неверный камень в файле.')
                desk.move(desk.coord(Move(row,col,stone)),stone)
            if desk.board!=data['board'] or desk.next_stone()!=data['next_stone']:
                raise ValueError('Поле не совпадает с историей.')
            return desk
        except (KeyError,TypeError,RecursionError) as error:
            raise ValueError('Неверный формат файла.') from error

def saved_games():
    return sorted(path.name for path in Path('.').glob('*.json')
                  if path!=AUTOSAVE and path.is_file())

def execute(desk,command):
    parts=command.strip().split(maxsplit=1)
    if not parts:
        return desk,False
    action=parts[0].lower()
    argument=parts[1] if len(parts)==2 else ''
    match action:
        case 'q':
            return desk,True
        case 'sq':
            desk.save(AUTOSAVE)
            return desk,True
        case '?':
            print(HELP)
        case '=':
            desk.start()
        case 's':
            desk.save(save_path(argument))
        case 'l':
            if argument:
                desk=Desk.load(save_path(argument))
            else:
                print('\n'.join(saved_games()) or 'Net sohraneniy.')
        case _:
            if action.startswith('-'):
                if argument or (action!='-' and not action[1:].isdigit()):
                    raise ValueError('Ошибка отмены.')
                count=1 if action=='-' else int(action[1:])
                desk.undo(count)
            else:
                desk.move(action,argument or None)
    return desk,False

def restore(desk):
    if not AUTOSAVE.exists():
        return desk
    try:
        if len(sys.argv)==1:
            desk=Desk.load(AUTOSAVE)
    except (ValueError,OSError) as error:
        print(f'Ошибка загрузки: {error}')
    finally:
        try:
            AUTOSAVE.unlink()
        except OSError as error:
            print(f'Ошибка удаления файла: {error}')
    return desk

def main():
    parser=argparse.ArgumentParser(description='Gomoku')
    parser.add_argument('-s',type=int,default=15,help='razmer polya')
    parser.add_argument('-w',type=int,default=5,help='dlina cepi')
    args=parser.parse_args()
    try:
        desk=restore(Desk(args.s,args.w))
    except ValueError as error:
        parser.error(str(error))
    while True:
        desk.show()
        if desk.win_line:
            print(desk.victory_message())
        last=desk.history[-1]
        try:
            command=input(f'Hod: {desk.coord(last)} {last.stone}. '
                            f'Ochered: {desk.next_stone()} > ')
            desk,quit_game=execute(desk,command)
            if quit_game:
                break
        except (ValueError,OSError,RuntimeError) as error:
            print(f'Ошибка: {error}')
        except (EOFError,KeyboardInterrupt):
            break

if __name__=='__main__':
    main()
