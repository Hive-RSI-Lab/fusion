set(srcs "app_main.c" "link.c" "net.c")
if(CONFIG_FUSOR_SIM)
    list(APPEND srcs "hal_sim.c")
else()
    list(APPEND srcs "hal_esp.c")
endif()

idf_component_register(SRCS ${srcs}
                       INCLUDE_DIRS "."
                       REQUIRES fusor_core fusor_plant
                                esp_driver_gpio esp_driver_ledc esp_driver_pcnt
                                esp_driver_uart esp_driver_usb_serial_jtag
                                esp_adc esp_timer esp_system nvs_flash
                                esp_netif esp_event esp_wifi esp_eth lwip)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter)
