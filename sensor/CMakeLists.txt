cmake_minimum_required(VERSION 3.13)

# Set PICO_SDK_PATH to your pico-sdk checkout (2.0 or newer), or use the VS Code
# Raspberry Pi Pico extension, which sets it for you.
include(pico_sdk_import.cmake)

project(water_sensor_injector C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(water_sensor_injector
    src/main.c
    src/si1133_emulator.c
    src/si1133_host.c
    src/si1133_math.c
    src/ds18b20.c
    src/vl53l1x.c
)

target_compile_options(water_sensor_injector PRIVATE -Wall -Wextra)
target_link_libraries(water_sensor_injector
    pico_stdlib
    pico_multicore
    pico_i2c_slave
    hardware_i2c
)

pico_enable_stdio_usb(water_sensor_injector 1)
pico_enable_stdio_uart(water_sensor_injector 0)
pico_add_extra_outputs(water_sensor_injector)

# Temperature sensor test: reads only the DS18B20 and prints it over USB serial.
# Builds temp_sensor_test.uf2 next to the main firmware.
add_executable(temp_sensor_test
    test/temp_sensor/main.c
    src/ds18b20.c
)
target_include_directories(temp_sensor_test PRIVATE src)
target_compile_options(temp_sensor_test PRIVATE -Wall -Wextra)
target_link_libraries(temp_sensor_test pico_stdlib)
pico_enable_stdio_usb(temp_sensor_test 1)
pico_enable_stdio_uart(temp_sensor_test 0)
pico_add_extra_outputs(temp_sensor_test)
