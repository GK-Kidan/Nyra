import geocoder
import python_weather
import asyncio

from Filter_Set import _filter

async def getweather(Place):
    async with python_weather.Client(unit=python_weather.METRIC) as client:
        weather = await client.get(Place)
        Daily_FC = []
        Hours_FC = []

        Hour = weather.datetime.hour
        Hour_Click = (round(Hour / 3)) + 1

        Cur_Desc = str(weather.description)
        Cur_Temp = str(weather.temperature)
        Cur_Rain = str(weather.precipitation * 100)

        Current_W_Data = (
                    Cur_Desc + " With a current temperature of " + Cur_Temp + " degrees celcius. With a " + Cur_Rain + " percent chance of rain")

        for daily in weather.daily_forecasts:
            Daily_FC.append(daily)

            # hourly forecasts
            for hourly in daily.hourly_forecasts:
                Hours_FC.append(hourly)

        Expected = str(Hours_FC[Hour_Click])
        Weather_Data_Hr = Expected.split()
        Temperature = Weather_Data_Hr[3]
        Desc = Weather_Data_Hr[4:(len(Weather_Data_Hr) - 1)]

        Description = ' '.join(str(x) for x in Desc)

        Temperature = _filter(Key="_weather",Code=Temperature)
        Description = _filter(Key="_weather",Code=Description)

        weather = (
                    f"The weather today is {Current_W_Data}. With it expected within the next 3 hours to have temperatures of "
                    f"{Temperature} degrees Celcius, and {Description}"
        )
        return weather


def _City(Info):
    Info = _filter(Key="_weather_2", Code=Info)

    if Info == "":
        Info = None
    else:
        pass

    return Info


def _Run(Info,Permission):
    City = _City(Info)
    if City != None:
        return (asyncio.run((getweather(City))))
    elif Permission == True:
        g = geocoder.ip('me')
        return (asyncio.run((getweather(str(g.city)))))
    elif Permission == False:
        return ("Cannot get current location due to missing permission, please state an existing location instead")

print(_Run("New York",True))
