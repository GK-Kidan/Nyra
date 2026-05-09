import geocoder
import python_weather
import asyncio

from Filter_Set import _filter

# Based on the location uses the python library to extract data and return the weather
async def _Weather(Place):
    #Initiates and starts the library
    async with python_weather.Client(unit=python_weather.METRIC) as client:
        # Gets the weather for the next couple days and hours and stores them
        weather = await client.get(Place)
        Daily_FC = []
        Hours_FC = []

        # Gets the weather in the next couple hours
        Hour = weather.datetime.hour
        Hour_Click = (round(Hour / 3)) + 1

        # Extracts description, temperature and chance of rain, currently
        Cur_Desc = str(weather.description)
        Cur_Temp = str(weather.temperature)
        Cur_Rain = str(weather.precipitation * 100)
        
        # Places all extracted data in a user friendly format
        Current_W_Data = (f"{Cur_Desc} With a current temperature of {Cur_Temp} degrees celcius. With a {Cur_Rain} percent chance of rain")

        # Fills in the arrays with the needed data
        for daily in weather.daily_forecasts:
            Daily_FC.append(daily)

            # hourly forecasts
            for hourly in daily.hourly_forecasts:
                Hours_FC.append(hourly)

        # The forecasted weather is extracted
        Expected = str(Hours_FC[Hour_Click])
        Weather_Data_Hr = Expected.split()
        Temperatuwre = Weather_Data_Hr[3]
        Desc = Weather_Data_Hr[4:(len(Weather_Data_Hr) - 1)]

        Description = ' '.join(str(x) for x in Desc)

        Temperature = _filter(Key="_weather",Code=Temperature)
        Description = _filter(Key="_weather",Code=Description)

        # Returns the current weather and what is forecasted.
        weather = (f"The weather today is {Current_W_Data}. With it expected within the next 3 hours to have temperatures of {Temperature} degrees Celcius, and {Description}")
        return weather

# Executes the main program
def _Run(City):
    if City != "":
        return (asyncio.run((_Weather(City))))
    else:
        g = geocoder.ip('me')
        return (asyncio.run((_Weather(str(g.city)))))
