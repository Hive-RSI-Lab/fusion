/* TCP telemetry over Wi-Fi (or QEMU's Ethernet). The control core takes only
 * ping, stop and off from TCP, so nothing on the network can raise HV. */
#include <errno.h>
#include <string.h>

#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include "sdkconfig.h"

#include "comms.h"

#if CONFIG_FUSOR_SIM && CONFIG_ETH_USE_OPENETH
#include "esp_eth.h"
#define USE_OPENETH 1
#else
#include "esp_wifi.h"
#define USE_OPENETH 0
#endif

#define CLIENTS 2

static const char *TAG = "net";

static int fds[CLIENTS] = { -1, -1 };
static fc_linebuf_t lines[CLIENTS];

#if USE_OPENETH
static bool bring_up(void)
{
    esp_netif_config_t nc = ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *netif = esp_netif_new(&nc);
    eth_mac_config_t mc = ETH_MAC_DEFAULT_CONFIG();
    eth_phy_config_t pc = ETH_PHY_DEFAULT_CONFIG();
    pc.autonego_timeout_ms = 100;
    esp_eth_config_t ec = ETH_DEFAULT_CONFIG(esp_eth_mac_new_openeth(&mc),
                                             esp_eth_phy_new_dp83848(&pc));
    esp_eth_handle_t eth;
    ESP_ERROR_CHECK(esp_eth_driver_install(&ec, &eth));
    ESP_ERROR_CHECK(esp_netif_attach(netif, esp_eth_new_netif_glue(eth)));
    ESP_ERROR_CHECK(esp_eth_start(eth));
    return true;
}
#else
static void on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (id == WIFI_EVENT_STA_START || id == WIFI_EVENT_STA_DISCONNECTED)
        esp_wifi_connect();
}

static bool bring_up(void)
{
    if (strlen(CONFIG_FUSOR_WIFI_SSID) == 0) {
        ESP_LOGW(TAG, "no Wi-Fi network set: TCP off");
        return false;
    }
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t ic = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&ic));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi, NULL));
    wifi_config_t wc = { 0 };
    strlcpy((char *)wc.sta.ssid, CONFIG_FUSOR_WIFI_SSID, sizeof(wc.sta.ssid));
    strlcpy((char *)wc.sta.password, CONFIG_FUSOR_WIFI_PASSWORD, sizeof(wc.sta.password));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wc));
    ESP_ERROR_CHECK(esp_wifi_start());
    return true;
}
#endif

static void drop(int i)
{
    close(fds[i]);
    fds[i] = -1;
}

/* A client that cannot take a whole line is dropped. */
static void send_to(int i, const char *buf, size_t n)
{
    if (fds[i] >= 0 && send(fds[i], buf, n, MSG_DONTWAIT) != (ssize_t)n)
        drop(i);
}

static int listen_socket(void)
{
    int s = socket(AF_INET, SOCK_STREAM, 0);
    struct sockaddr_in a = {
        .sin_family = AF_INET,
        .sin_port = htons(CONFIG_FUSOR_TCP_PORT),
        .sin_addr.s_addr = htonl(INADDR_ANY),
    };
    int one = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    if (s < 0 || bind(s, (struct sockaddr *)&a, sizeof(a)) != 0 || listen(s, CLIENTS) != 0) {
        ESP_LOGE(TAG, "listen failed: errno %d", errno);
        if (s >= 0)
            close(s);
        return -1;
    }
    return s;
}

static void net_task(void *arg)
{
    static comms_out_t out;
    int server = listen_socket();

    while (server >= 0) {
        fd_set rd;
        FD_ZERO(&rd);
        FD_SET(server, &rd);
        int top = server;
        for (int i = 0; i < CLIENTS; i++) {
            if (fds[i] >= 0) {
                FD_SET(fds[i], &rd);
                if (fds[i] > top)
                    top = fds[i];
            }
        }
        struct timeval tv = { .tv_usec = 20000 };
        if (select(top + 1, &rd, NULL, NULL, &tv) > 0) {
            for (int i = 0; i < CLIENTS; i++) {
                if (fds[i] < 0 || !FD_ISSET(fds[i], &rd))
                    continue;
                char rx[64];
                int n = recv(fds[i], rx, sizeof(rx), 0);
                if (n <= 0)
                    drop(i);
                else
                    comms_receive(&lines[i], rx, n, FC_SRC_TCP, i);
            }
            if (FD_ISSET(server, &rd)) {
                int c = accept(server, NULL, NULL);
                int i = 0;
                while (i < CLIENTS && fds[i] >= 0)
                    i++;
                if (c >= 0 && i < CLIENTS) {
                    fds[i] = c;
                    memset(&lines[i], 0, sizeof(lines[i]));
                } else if (c >= 0) {
                    close(c);
                }
            }
        }
        while (xQueueReceive(comms_tcp_out, &out, 0) == pdTRUE) {
            for (int i = 0; i < CLIENTS; i++)
                if (out.client < 0 || out.client == i)
                    send_to(i, out.data, out.len);
        }
    }
    vTaskDelete(NULL);
}

void net_start(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    if (bring_up())
        xTaskCreatePinnedToCore(net_task, "net", 4096, NULL, 4, NULL, 0);
}
