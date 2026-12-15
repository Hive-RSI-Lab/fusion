set(srcs "app_main.c" "link.c")
if(CONFIG_HTS_SIM)
    list(APPEND srcs "hal_sim.c")
else()
    list(APPEND srcs "hal_esp.c")
endif()

idf_component_register(SRCS ${srcs}
                       INCLUDE_DIRS "."
                       REQUIRES hts_core hts_plant
                                esp_driver_gpio esp_driver_ledc esp_driver_spi
                                esp_driver_i2c esp_driver_uart
                                esp_driver_usb_serial_jtag
                                esp_adc esp_timer esp_system)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter)
