#---------------------------------------------#
#
# rainmanweather.py
#
# File that connects to the Rainman weahter station utilizng a 
# Raspbery Pi Zero and an RFM9x 900MHz radio module
#
# This is based off the adafruit library to communicate with the LoRa radio
#
# This program will then decode the packet recieved by the LoRa Radio
# Also keeps track of the incoming packet statistics
#
#---------------------------------------------#


import time
import sys
import busio
import board
from digitalio import DigitalInOut, Direction, Pull

# Import the RFM9x radio module.
import adafruit_rfm9x

# Import Rich Text for output formatting
from rich.console import Console
from rich.table import Table
console = Console()
class PacketInfo():
    def __init__(self):
        self.pktnumber = 0
        self.hex = bytearray()
        self.start = None
        self.device = None
        self.id = None
        self.lowbattery = None
        self.avewindspeed = None
        self.gustwindspeed = None
        self.winddirection = None
        self.rainfall = None
        self.temperature = None
        self.humidity = None
        self.light = None
        self.uv = None
        self.crc = None
        

class WeatherStationRadio():
    def __init__(self):
        # Configure RFM9x LoRa Radio
        self.CS = DigitalInOut(board.CE1)
        self.RESET = DigitalInOut(board.D25)
        self.SPI = busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO)
        self.BANDWIDTH = 500000
        self.FREQUENCY = 915.8
        self.PKT = PacketInfo()

    def ConnectToRadio(self):
        # Attempt to set up the RFM9x Module
        try:
            self.rfm9x = adafruit_rfm9x.RFM9x(self.SPI, self.CS, self.RESET, self.FREQUENCY)
            self.rfm9x.signal_bandwidth= self.BANDWIDTH
            console.print("")
            console.print('[deep_sky_blue4]Succesfully Connected to RFM9X![/deep_sky_blue4]')
            console.print("")
            return 1

        except RuntimeError as error:
            # Thrown on version mismatch
            print('RFM9x Error: ', error)
            return 0

    def StartListeningLoop(self):
        # Starts a While Loop that listens for incoming messages every 100ms
        # In order to exit loop, send a keyboard interrupt

        console.print ('[red]Now Listening for Incoming Packets:[/red]')
        try:
            while True:
                packet = None
                # check for packet rx
                packet = self.rfm9x.receive(with_header = True)
    
                if packet:
                    
                    self.PKT.hex = packet
                    self.PKT.pktnumber += 1
                    #print(f'Received Packet with strength : {self.rfm9x.last_rssi}dB')
                    self.PKT.length = len(self.PKT.hex)
                    console.print(f"Received Packet, Number: {self.PKT.pktnumber} with Length: {self.PKT.length} ")
                    console.print(f"Hex Packet: {self.PKT.hex.hex()}")
                    if self.PKT.length  == 15:
                        self.DecodePacket()
                    

                time.sleep(.1)
        except KeyboardInterrupt:
            sys.stderr.write('\nStopped by User\n')
            sys.stdout.write("\033[17B")

    def DecodePacket(self):

        self.PKT.start = self.PKT.hex[0]
        self.PKT.device = self.PKT.hex[1] >> 4
        self.PKT.id = ((self.PKT.hex[1] & 0x0F) << 4 ) | self.PKT.hex[2] >> 4
        nibble6 = self.PKT.hex[2] & 0x0F
        self.PKT.lowbattery = nibble6 >> 3
        self.PKT.avewindspeed = ((((nibble6 & 0x04) >> 2) << 8) | self.PKT.hex[3]) * 0.2237 # In mph
        self.PKT.gustwindspeed = ((((nibble6 & 0x02) >> 1) << 8) | self.PKT.hex[4])* 0.2237 # In mph
        self.PKT.winddirection = ((nibble6 & 0x01) << 8) | self.PKT.hex[5]                 # In degrees
        self.PKT.rainfall = ((self.PKT.hex[6] <<8) | self.PKT.hex[7]) /254                # In inches
        self.PKT.temperature = ((((self.PKT.hex[8] & 0x0F) << 8 ) | self.PKT.hex[9])-400 )/ 10 #in Deg F
        self.PKT.humidity = self.PKT.hex[10]
        nibble17 = self.PKT.hex[8] >> 4
        self.PKT.light = (nibble17 & 0x03 ) << 16 | (self.PKT.hex[11] <<8) | self.PKT.hex[12]
        self.PKT.uv = self.PKT.hex[13]
        self.PKT.crc = self.PKT.hex[14]


        self.printPacketInfo()
    
    def printPacketInfo(self):

        

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Name", style="dim", width=20)
        table.add_column("Hex Code")
        table.add_column("Value", justify="right")

        table.add_row(
            "START", "0x{:02X}".format(self.PKT.start), str(self.PKT.start) )
        table.add_row(
            "DEVICE", "0x{:02X}".format(self.PKT.device), str(self.PKT.device))
        table.add_row(
            "Low Battery", "0x{:02X}".format(self.PKT.lowbattery), str(self.PKT.lowbattery))
        table.add_row(
            "Ave Wind Speed (mph)", "0x{:04X}".format(int(self.PKT.avewindspeed/0.2237)), "{:.1f}".format(self.PKT.avewindspeed))
        table.add_row(
            "Gusts (mph)", "0x{:04X}".format(int(self.PKT.gustwindspeed/0.2237)), "{:.1f}".format(self.PKT.gustwindspeed))
        table.add_row(
            "Wind Direction", "0x{:04X}".format(self.PKT.winddirection), str(self.PKT.winddirection))
        table.add_row(
            "Rainfall (in)", "0x{:04X}".format(int(self.PKT.rainfall*254)),"{:.1f}".format(self.PKT.rainfall))
        table.add_row(
            "Temperature (F)", "0x{:04X}".format(int((self.PKT.temperature*10) + 400)), str(self.PKT.temperature))
        table.add_row(
            "Humidty", "0x{:02X}".format(self.PKT.humidity), str(self.PKT.humidity))
        table.add_row(
            "Light", "0x{:04X}".format(self.PKT.light), str(self.PKT.light))
        table.add_row(
            "UV", "0x{:02X}".format(self.PKT.uv), str(self.PKT.uv))

        console.print(table)
        #Move the cursor back up to overwrite the previous data
        sys.stdout.write("\x1b[17A\x1b[2K")
        

if __name__ == '__main__':
    WS = WeatherStationRadio()
    if(WS.ConnectToRadio()):
        WS.StartListeningLoop()