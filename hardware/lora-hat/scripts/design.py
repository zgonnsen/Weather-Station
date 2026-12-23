# Single source of truth for the Pi 4B LoRa HAT: parts, values, footprints, nets.
NC=None
PI_NETS={2:'+5V',4:'+5V',6:'GND',9:'GND',14:'GND',20:'GND',25:'GND',30:'GND',34:'GND',39:'GND',
         19:'SPI_MOSI',21:'SPI_MISO',23:'SPI_SCK',26:'LORA_CS',22:'LORA_RST',15:'LORA_DIO0',13:'RX_LED'}
PI_GPIO={1:'3V3',2:'5V',3:'GPIO2/SDA',4:'5V',5:'GPIO3/SCL',6:'GND',7:'GPIO4',8:'GPIO14/TXD',9:'GND',10:'GPIO15/RXD',
 11:'GPIO17',12:'GPIO18',13:'GPIO27',14:'GND',15:'GPIO22',16:'GPIO23',17:'3V3',18:'GPIO24',19:'GPIO10/MOSI',20:'GND',
 21:'GPIO9/MISO',22:'GPIO25',23:'GPIO11/SCLK',24:'GPIO8/CE0',25:'GND',26:'GPIO7/CE1',27:'ID_SD',28:'ID_SC',29:'GPIO5',30:'GND',
 31:'GPIO6',32:'GPIO12',33:'GPIO13',34:'GND',35:'GPIO19',36:'GPIO16',37:'GPIO26',38:'GPIO20',39:'GND',40:'GPIO21'}
pi={str(i):PI_NETS.get(i,NC) for i in range(1,41)}
C0805='Capacitor_SMD:C_0805_2012Metric'
PARTS=[
 ('J1','Connector_Generic:Conn_02x20_Odd_Even','Pi GPIO (2x20 socket)','Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical',pi,False,
   'Raspberry Pi 40-pin header. Mount on the BOTTOM side so the HAT stacks on the Pi 4B.'),
 ('J2','Connector_Generic:Conn_01x09','RFM95W breakout','Connector_PinSocket_2.54mm:PinSocket_1x09_P2.54mm_Vertical',
   {'1':'+5V','2':'GND','3':NC,'4':'LORA_DIO0','5':'SPI_SCK','6':'SPI_MISO','7':'SPI_MOSI','8':'LORA_CS','9':'LORA_RST'},False,
   'Adafruit RFM95W (product 3072) 9-pin row: VIN GND EN G0 SCK MISO MOSI CS RST'),
 ('J5','Connector_Generic:Conn_01x05','RFM95W G1-G5','Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical',
   {'1':NC,'2':NC,'3':NC,'4':NC,'5':NC},False,
   'Adafruit RFM95W 5-pin row on the antenna edge: G1 G2 G3 G4 G5 (DIO1-DIO5). Holds the breakout level; not wired.'),
 ('J3','Connector:Conn_Coaxial','SMA edge','Connector_Coaxial:SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount',{'1':'RF_ANT','2':'GND'},False,
   'Edge-launch SMA jack for an external 915 MHz antenna, Samtec SMA-J-P-H-ST-EM1 (1.6 mm board)'),
 ('J4','Connector:Conn_Coaxial','u.FL','Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',{'1':'RF_ANT','2':'GND'},False,
   'Short u.FL to u.FL jumper to the u.FL fitted on the RFM95W breakout'),
 ('R1','Device:R','470R 1/4 W','Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',{'1':'RX_LED','2':'LED_A'},False,'Through-hole 1/4 W axial resistor, 0.4 in lead spacing. LED current limit, about 3 mA from 3.3 V'),
 ('D1','Device:LED','Green 5 mm (RX)','LED_THT:LED_D5.0mm',{'1':'GND','2':'LED_A'},False,'Through-hole green LED, 0.1 in lead spacing (a 3 mm LED fits the same holes). Flat side / short lead = cathode = square pad. Lights when a LoRa packet is received (GPIO27)'),
 ('C1','Device:C_Polarized','10uF 16V','Capacitor_THT:CP_Radial_D4.0mm_P1.50mm',{'1':'+5V','2':'GND'},False,'Through-hole electrolytic, 4 mm dia, 1.5 mm lead spacing (a 5 mm cap with 2 mm leads also fits). Square pad = +. Radio supply bulk at J2'),
 ('H1','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H2','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H3','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H4','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
]
POWER={'GND':'power:GND','+5V':'power:+5V'}
