from Filter_Set import _filter

History = "../Files/Calc_History.txt"

def _History(Info, Type, Read=False):
   if Type and Info != "":
       with open(History, "a+") as f:
           Data = ("Q: " + str(Info))
           f.write(Data)
           f.close()

   elif Type == False and Info != "":
       with open(History, "a+") as f:
           Data = ("A: " + str(Info))
           f.write(Data)
           f.close()

   if Read:
       with open(History, "r+") as f:
           Last_Ans = f.read(-1)
           return _filter(Key="_calculator",Code=Last_Ans)

def Tokeniser(data):
   Array = data.split()

   Addition = ["_Add","add", "plus"]
   Subtraction = ["_Sub", "sub", "minus", "subtract"]
   Division = ["_Div", "div", "dividend", "divided", "divide"]
   Multiplication = ["_Mult", "mult", "multiply", "times"]
   PowerOf = ["_Pow", "power", "powered"]
   Squared = ["_Sqr", "squared", "square"]
   Cubed = ["_Cub", "cubed", "cube"]
   RootOf = ["_Rt", "root"]
   PercentOf = ["_Perc", "percent"]

   Tokens_Array = [Addition,Subtraction,Division,Multiplication,
                   PowerOf,Squared,Cubed,RootOf,PercentOf]

   for i in Tokens_Array:
       for k in i:
           if k in Array:
               Array[Array.index(k)] = i[0]

   return Array

Operation_Class_1 = ["_Add", "_Div", "_Mult", "_Sub", "_Perc"]
Operation_Class_2 = ["_Rt", "_Sqr", "_Cub", "_Pow"]

def Calculate(x, y, k):
   try:
       x = float(x)
       y = float(y)
   except:
       x = float(x)
       y = 0

   match k:
       case "_Add":
           return x + y
       case "_Sub":
           return x - y
       case "_Div":
           return x / y
       case "_Mult":
           return x * y
       case "_Pow":
           return x ** y
       case "_Sqr":
           return x ** 2
       case "_Cub":
           return x ** 3
       case "_Rt":
           return x ** 0.5
       case "_Perc":
           return ((x / 100) * y)

def BODMAS(Data):
   Array = Tokeniser(Data)
   Order = []
   Main = ["_Sqr", "_Cub", "_Pow", "_Rt", "_Perc", "_Div", "_Mult", "_Add", "_Sub"]

   for k in Main:
       for i in Array:
           if k == i:
               Order.append(k)

   for k in Order:
       for i in Array:
           if i in k:
               a = float(Array[Array.index(i) - 1])
               try:
                   b = (Array[Array.index(i) + 1])
               except:
                   b = (Array[Array.index(i)])
               Array[Array.index(i) - 1] = str(Calculate(a, b, k))
               if k in Operation_Class_2:
                   Array.pop(Array.index(k))
               elif k in Operation_Class_1:
                   z = Array.index(k)
                   Array.pop(z)
                   Array.pop(z)
   Answer = Array[-1]
   _History(Answer, False)
   return Answer

def Calculator(Statement):
   _History(Statement, True)
   Initial_Run = _filter(Key= "_calculator", Code=Statement)
   return BODMAS(Initial_Run)
