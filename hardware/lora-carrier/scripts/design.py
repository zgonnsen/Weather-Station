# Single source of truth for the carrier board: parts, values, footprints, nets.
NC=None
PI_NETS={1:'+3V3',2:'+5V',4:'+5V',6:'GND',9:'GND',14:'GND',20:'GND',25:'GND',30:'GND',34:'GND',39:'GND',
         19:'SPI_MOSI',21:'SPI_MISO',23:'SPI_SCK',26:'LORA_CS',22:'LORA_RST',15:'LORA_DIO0'}
PI_GPIO={1:'3V3',2:'5V',3:'GPIO2/SDA',4:'5V',5:'GPIO3/SCL',6:'GND',7:'GPIO4',8:'GPIO14/TXD',9:'GND',10:'GPIO15/RXD',
 11:'GPIO17',12:'GPIO18',13:'GPIO27',14:'GND',15:'GPIO22',16:'GPIO23',17:'3V3',18:'GPIO24',19:'GPIO10/MOSI',20:'GND',
 21:'GPIO9/MISO',22:'GPIO25',23:'GPIO11/SCLK',24:'GPIO8/CE0',25:'GND',26:'GPIO7/CE1',27:'ID_SD',28:'ID_SC',29:'GPIO5',30:'GND',
 31:'GPIO6',32:'GPIO12',33:'GPIO13',34:'GND',35:'GPIO19',36:'GPIO16',37:'GPIO26',38:'GPIO20',39:'GND',40:'GPIO21'}
pi={str(i):PI_NETS.get(i,NC) for i in range(1,41)}
pi['1']=NC; pi['17']=NC  # 3V3 not used (radio is powered from 5V through the breakout's own regulator)

R0603='Resistor_SMD:R_0603_1608Metric'; C0603='Capacitor_SMD:C_0603_1608Metric'; L0603='Inductor_SMD:L_0603_1608Metric'
C0805='Capacitor_SMD:C_0805_2012Metric'
# ref, lib_id, value, footprint, {pin:net}, dnp, description
PARTS=[
 ('J1','Connector_Generic:Conn_02x20_Odd_Even','Pi Zero GPIO (2x20 socket)','Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical',pi,False,
   'Raspberry Pi Zero W 40-pin header. Mount on the BOTTOM side so the board stacks on the Pi.'),
 ('J2','Connector_Generic:Conn_01x09','RFM95W breakout','Connector_PinSocket_2.54mm:PinSocket_1x09_P2.54mm_Vertical',
   {'1':'+5V','2':'GND','3':NC,'4':'LORA_DIO0','5':'SPI_SCK','6':'SPI_MISO','7':'SPI_MOSI','8':'LORA_CS','9':'LORA_RST'},False,
   'Adafruit RFM95W (product 3072) 9-pin row: VIN GND EN G0 SCK MISO MOSI CS RST'),
 ('J3','Connector:Conn_Coaxial','SMA edge','Connector_Coaxial:SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount',{'1':'RF_ANT','2':'GND'},False,
   'Edge-launch SMA jack for an external 915 MHz antenna, Samtec SMA-J-P-H-ST-EM1 (1.6 mm board)'),
 ('D1','Device:D_TVS','ESD DNP','Diode_SMD:D_0603_1608Metric',{'1':'RF_ANT','2':'GND'},True,
   'Optional low-capacitance RF ESD suppressor, e.g. Bourns CG0603MLC-05E. Fit for outdoor antennas.'),
 ('C1','Device:C','DNP',C0603,{'1':'RF_ANT','2':'GND'},True,'Pi-match shunt 1 (C or L), C0G/high-Q'),
 ('L1','Device:L','0R',L0603,{'1':'RF_ANT','2':'RF_MATCH'},False,'Pi-match series element, 0 ohm link until tuned'),
 ('C2','Device:C','DNP',C0603,{'1':'RF_MATCH','2':'GND'},True,'Pi-match shunt 2 (C or L), C0G/high-Q'),
 ('FL1','RF_Filter:B3715','B39921B3588U410','Filter:Filter_SAW_Epcos_DCC6C_3x3mm',
   {'1':'GND','2':'RF_MATCH','3':'GND','4':'GND','5':'RF_FILT','6':'GND'},False,
   '915 MHz SAW band-pass, 3x3 mm DCC6C. Rejects 850/900 MHz cellular and paging interference.'),
 ('R1','Device:R','0R DNP',R0603,{'1':'RF_MATCH','2':'RF_FILT'},True,'Fit only if FL1 is not fitted'),
 ('C3','Device:C','100pF C0G',C0603,{'1':'RF_FILT','2':'LNA_IN'},False,'LNA input DC block'),
 ('U1','RF_Amplifier:PGA-103','PGA-103+','Package_TO_SOT_SMD:SOT-89-3',{'1':'LNA_IN','2':'GND','3':'LNA_OUT'},False,
   'Mini-Circuits PGA-103+ LNA, 0.6 dB NF, ~16 dB gain at 1 GHz, 5 V ~97 mA. SPF5189Z is pin compatible.'),
 ('C4','Device:C','100pF C0G',C0603,{'1':'LNA_OUT','2':'RF_OUT'},False,'LNA output DC block'),
 ('R2','Device:R','0R DNP',R0603,{'1':'RF_FILT','2':'RF_OUT'},True,'Fit only if U1 is not fitted (also leave out L2 and R3)'),
 ('L2','Device:L','120nH',L0603,{'1':'LNA_OUT','2':'LNA_VCC'},False,'LNA bias choke, 0603 wire-wound'),
 ('FB1','Device:FerriteBead_Small','600R',L0603,{'1':'LNA_5V','2':'LNA_VCC'},False,'Supply filter, e.g. BLM18PG601'),
 ('C5','Device:C','100pF C0G',C0603,{'1':'LNA_VCC','2':'GND'},False,'RF bypass at choke'),
 ('C6','Device:C','100nF',C0603,{'1':'LNA_VCC','2':'GND'},False,'Bypass'),
 ('C7','Device:C','10uF',C0805,{'1':'LNA_5V','2':'GND'},False,'LNA supply bulk'),
 ('R3','Device:R','0R',R0603,{'1':'+5V','2':'LNA_5V'},False,'Remove to switch the LNA off'),
 ('J4','Connector:Conn_Coaxial','u.FL','Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',{'1':'RF_OUT','2':'GND'},False,
   'Short u.FL to u.FL jumper to the u.FL fitted on the RFM95W breakout'),
 ('C8','Device:C','10uF',C0805,{'1':'+5V','2':'GND'},False,'Radio supply bulk at J2'),
 ('H1','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H2','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H3','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
 ('H4','Mechanical:MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},False,''),
]
POWER={'GND':'power:GND','+5V':'power:+5V'}
