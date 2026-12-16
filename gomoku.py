import argparse
import json
import sys
from base64 import b32encode,b32decode
from functools import cache
from pathlib import Path
from string import ascii_uppercase
from typing import NamedTuple

X='X'
O='O'
EMPTY=chr(183)
SIZES=range(3,26,2)
LENGTHS=range(3,6)
DEFAULT_SIZE=15
DEFAULT_W=5
LETTERS=ascii_uppercase
DIRECTIONS=((0,1),(1,0),(1,1),(1,-1))
AUTOSAVE=Path('.gomoku_autosave.json')
SAVE_PREFIX='save_'
VERSION=1
HELP=f"""Команды:
q - выход
sq - сохранить и выйти
? - справка
= - новая игра
- - отмена хода
-N - отмена N ходов
b2 - ход в B2
c3 {X.lower()} - поставить {X} в C3 (или {O})
s имя - сохранить
l имя - загрузить
l - список сохранений"""
SIZE_HELP='Размер поля - нечетное число от 3 до 25.'
W_HELP='Длина цепочки - от 3 до 5.'
START_HELP=f'-s: {SIZE_HELP}\n-w: {W_HELP}'

class Move(NamedTuple):
    row: int
    col: int
    stone: str

class GameError(ValueError):
    pass

@cache
def find_win_start(line,w):
    x=line.find(X*w)
    o=line.find(O*w)
    if x==-1:
        return o
    if o==-1:
        return x
    return min(x,o)

def save_path(name):
    if not name:
        raise GameError('Введите имя сохранения.')
    code=b32encode(name.encode()).decode()
    return Path(f'{SAVE_PREFIX}{code}.json')

def saved_games():
    names=[]
    for path in Path('.').glob(f'{SAVE_PREFIX}*.json'):
        if path.is_file():
            try:
                names.append(b32decode(path.stem.removeprefix(SAVE_PREFIX)).decode())
            except ValueError:
                continue
    return sorted(names)

class Desk:
    def __init__(self,size=DEFAULT_SIZE,w=DEFAULT_W):
        self.S=size
        self.W=w
        self.header='   '+' '.join(LETTERS[:self.S])
        self.row_format='{:2} '+'{} '*self.S+'{:2}'
        self.start()

    def start(self):
        self.board=[[EMPTY]*self.S for _ in range(self.S)]
        center=self.S//2
        self.board[center][center]=X
        self.history=[Move(center,center,X)]
        self.win_line=[]
        self.messages=[]

    def next_stone(self):
        return O if self.history[-1].stone==X else X

    def inside(self,row,col):
        return 0<=row<self.S and 0<=col<self.S

    def parse_coord(self,coord):
        letter=coord[:1].upper()
        number=coord[1:]
        if len(letter)!=1 or letter not in LETTERS or not number.isdecimal():
            raise GameError('Введите координаты, например B2.')
        row=int(number)-1
        col=LETTERS.index(letter)
        if not self.inside(row,col):
            raise GameError('За границами поля.')
        return row,col

    def coord(self,move):
        return f'{LETTERS[move.col]}{move.row+1}'

    def show(self):
        rows=[self.row_format.format(r+1,*self.board[r],r+1)
              for r in range(self.S-1,-1,-1)]
        print(self.header,*rows,self.header,sep='\n')

    def place(self,move):
        self.board[move.row][move.col]=move.stone
        self.history.append(move)
        self.win_line=self.find_win_line()

    def move(self,coord,stone=None):
        row,col=self.parse_coord(coord)
        if self.board[row][col]!=EMPTY:
            raise GameError('Клетка занята.')
        stone=self.next_stone() if stone is None else stone.upper()
        if stone not in (X,O):
            raise GameError(f'Нужен {X} или {O}.')
        move=Move(row,col,stone)
        self.place(move)
        if self.win_line:
            coords=' '.join(self.coord(m) for m in self.win_line)
            self.messages.append(f'Победа {self.win_line[0].stone}: {coords}')
        return move

    def undo(self,count=1):
        if count<1:
            raise GameError('Число ходов должно быть больше 0.')
        keep=max(1,len(self.history)-count)
        for move in self.history[keep:]:
            self.board[move.row][move.col]=EMPTY
        del self.history[keep:]
        if any(self.board[m.row][m.col]!=m.stone for m in self.win_line):
            self.win_line=[]

    def find_win_line(self):
        if self.win_line:
            return self.win_line
        last=self.history[-1]
        for dr,dc in DIRECTIONS:
            coords=[(last.row+dr*i,last.col+dc*i)
                    for i in range(1-self.W,self.W)]
            line=[Move(r,c,self.board[r][c]) for r,c in coords if self.inside(r,c)]
            symbols=''.join(m.stone for m in line)
            start=find_win_start(symbols,self.W)
            if start!=-1:
                return line[start:start+self.W]
        return []

    def save(self,name=None):
        path=AUTOSAVE if name is None else save_path(name)
        data={'version':VERSION,'size':self.S,'w':self.W,'history':self.history}
        path.write_text(json.dumps(data),encoding='utf-8')

    @staticmethod
    def load(name=None,autoload=True):
        path=AUTOSAVE if name is None else save_path(name)
        if name is None and not path.exists():
            return None
        try:
            if name is None and not autoload:
                return None
            data=json.loads(path.read_text(encoding='utf-8'))
            if data.get('version')!=VERSION:
                raise GameError('Несовместимая версия сохранения.')
            desk=Desk(data['size'],data['w'])
            for move in data['history'][1:]:
                desk.place(Move(*move))
            return desk
        finally:
            if name is None:
                path.unlink()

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
            desk.save()
            return desk,True
        case '?':
            desk.messages.append(HELP)
        case '=':
            desk.start()
        case 's':
            desk.save(argument)
        case 'l':
            if argument:
                desk=Desk.load(argument)
            else:
                desk.messages.extend(saved_games() or ['Нет сохранений.'])
        case _:
            if action.startswith('-'):
                if argument or (action!='-' and not action[1:].isdecimal()):
                    raise GameError('Ошибка отмены.')
                desk.undo(1 if action=='-' else int(action[1:]))
            else:
                desk.move(action,argument or None)
    return desk,False

def size_arg(value):
    try:
        size=int(value)
        if size in SIZES:
            return size
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(SIZE_HELP)

def win_arg(value):
    try:
        w=int(value)
        if w in LENGTHS:
            return w
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(W_HELP)

class GameParser(argparse.ArgumentParser):
    def exit(self,status=0,message=None):
        try:
            Desk.load(autoload=False)
        except OSError:
            print('Не удалось удалить автосохранение.')
        super().exit(status,message)

    def error(self,message):
        self.exit(2,f'Ошибка параметров запуска.\n{START_HELP}\n')

def main(size,w,autoload):
    desk=Desk(size,w)
    try:
        desk=Desk.load(autoload=autoload) or desk
    except GameError as error:
        desk.messages.append(str(error))
    except Exception:
        desk.messages.append('Не удалось загрузить сохранение.')
    while True:
        try:
            desk.show()
            if desk.messages:
                print(*desk.messages,sep='\n')
                desk.messages.clear()
            last=desk.history[-1]
            command=input(f'Ход: {desk.coord(last)} {last.stone}. '
                          f'Очередь: {desk.next_stone()} > ')
            desk,quit_game=execute(desk,command)
            if quit_game:
                break
        except EOFError:
            break
        except GameError as error:
            desk.messages.append(f'Ошибка: {error}')
        except Exception:
            desk.messages.append('Не удалось выполнить команду.')

if __name__=='__main__':
    parser=GameParser(description='Гомоку',add_help=False)
    parser.add_argument('-s',type=size_arg,default=DEFAULT_SIZE)
    parser.add_argument('-w',type=win_arg,default=DEFAULT_W)
    parser.add_argument('-h','--help',action='store_true')
    args=parser.parse_args()
    if args.help:
        print(START_HELP)
        parser.exit()
    else:
        main(args.s,args.w,len(sys.argv)==1)
