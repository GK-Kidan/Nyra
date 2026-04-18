import json

Clear_JSON = "C:/Users/GKTit/Documents/Nyra/Prototype_3/Files/Filter_Set.json"

def initialise():
    with open(Clear_JSON, "w+") as f:
        File = {
            "_google": ["description"],
            "_weather": ["temperature=", "description=", "[", "]", ",", "'", "'"],
            "_weather_2": ["what's the weather like", "weather"],
            "_volume": ["increase", "reduce", "decrease", "volume", "up ", "down ", "by ", "raise ", "% ", "percent "],
            "_calculator": ["what's ", "what is ", "what ", "is ", "calculator ", "by ", "the ", "of ", "off ", "to ", "'s ","A: "],
            "_UI": ["open", "please","close","the","a","now"],
            "_reminder": ["please", "add", "remove", "delete", "at","every"],
            "_timer": ["set ", "timer ", "make ", "a ", "create "]
        }
        json.dump(File, f)

initialise()

def _filter(Key, Code, One_Off=False, Custom_Set = None, Swap = None):
    with open(Clear_JSON, "r+") as f:
        JSON_Data = json.load(f)
        Filter_List = JSON_Data[Key]

        if Custom_Set != None and Key == None:
            Filter_List = Custom_Set

        if Swap != None:
            for words in Custom_Set:
                Code = Code.replace(words, Swap)
            return Code

        if One_Off == True:
            for words in Filter_List:
                Code = Code.replace(words, "", 1)
        else:
            for words in Filter_List:
                Code = Code.replace(words, "")

        return Code


