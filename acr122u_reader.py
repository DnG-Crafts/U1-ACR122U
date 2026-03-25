import logging
import threading
import time
import nfc
import usb.core
import usb.util

ACR122U_CHANNEL_NUMS                    = 4
ACR122U_OK                              = 0
ACR122U_ERR                             = -1
ACR122U_CARD_READ_ERR                   = -29
ACR122U_CARD_INFO_READ                  = 0
ACR122U_CARD_INFO_CLEAR                 = 1
ACR122U_MIFARE_CARD_TYPE_UNKNOWN        = 0xFF
ACR122U_MIFARE_CARD_TYPE_M1             = 0x08
ACR122U_MIFARE_CARD_TYPE_NTAG           = 0x00

class ACR122UReader:
    def __init__(self, config) -> None:
        self.printer = config.get_printer()
        self.reactor = self.printer.get_reactor()
        self._cb = None
        self._run = True
        self._read_req = [False] * ACR122U_CHANNEL_NUMS
        self._cached_card_type = None
        self._cached_card_data = None
        self._cached_time = 0
        self.clf = None
        self.vid = config.getint('usb_vendor_id', 1839) 
        self.pid = config.getint('usb_product_id', 8704)
        self.cache_expire = config.getint('tag_expiry', 5) * 60
        self.printer.register_event_handler("klippy:ready", self._handle_ready)
        self.printer.register_event_handler("klippy:shutdown", self._handle_shutdown)

    def _handle_ready(self):
        t = threading.Thread(target=self._bg_thread)
        t.daemon = True
        t.start()

    def _bg_thread(self):
        time.sleep(5) 
        while self._run:
            if self.clf is None:
                try:
                    dev = usb.core.find(idVendor=self.vid, idProduct=self.pid)
                    if dev:
                        try:
                            if dev.is_kernel_driver_active(0):
                                dev.detach_kernel_driver(0)
                            dev.reset()
                            time.sleep(2) 
                        except: pass
                    
                    path = f'usb:{self.vid:04x}:{self.pid:04x}'
                    self.clf = nfc.ContactlessFrontend(path)
                    logging.info(f"ACR122U: Connected and starting background scan")
                except Exception as e:
                    self.clf = None
                    time.sleep(5)
                    continue

            try:
                if self._cached_card_data is not None:
                    if (time.time() - self._cached_time) > self.cache_expire:
                        self._cached_card_type = None
                        self._cached_card_data = None
                        self.clf.device.chipset.set_buzzer_and_led_to_default()
                        logging.info(f"ACR122U: Memory cleared after {self.cache_expire/60} minutes")
            
            
                target = self.clf.sense(nfc.clf.RemoteTarget('106A'), iterations=2, interval=0.1)
                if target:
                    try:
                        tag = nfc.tag.activate(self.clf, target)
                        c_type, c_data = self._internal_read_dump(tag)
                        if c_data:
                            self._cached_card_type = c_type
                            self._cached_card_data = c_data
                            self._cached_time = time.time()
                            logging.info(f"ACR122U: Tag tapped and saved to memory")
                            self.clf.device.chipset.set_buzzer_and_led_to_active(duration_in_ms=100)
                            time.sleep(3.0)
                    except Exception as scan_err:
                        logging.debug(f"ACR122U: Scan error: {scan_err}")

                for ch in range(ACR122U_CHANNEL_NUMS):
                    if self._read_req[ch]:
                        self._handle_channel_request(ch)
                        self._read_req[ch] = False
                
                time.sleep(0.2)
            except Exception as loop_err:
                if self.clf: self.clf.close()
                self.clf = None
                logging.debug(f"ACR122U: Loop error: {loop_err}")
                time.sleep(1) 

    def _internal_read_dump(self, tag):
        if isinstance(tag, nfc.tag.tt2.Type2Tag):
            full_data = bytearray()
            stop_page = 132 
            ndef_discovered = False
            for i in range(0, 133, 4):
                if i > stop_page:
                    break
                try:
                    data = tag.read(i)
                    if not data:
                        break
                    full_data.extend(data)
                    if i == 0:
                        cc_size_byte = data[14]
                        if cc_size_byte == 0x12:
                            logging.warning("ACR122U: NTAG213 detected. Aborting read.")
                            return None, None 
                    if not ndef_discovered and i <= 4 < i + 4:
                        offset = (4 - i) * 4
                        if data[offset] == 0x03:
                            l_byte = data[offset + 1]
                            if l_byte < 0xFF:
                                ndef_len = l_byte
                                header_size = 2 
                            else:
                                ndef_len = (data[offset + 2] << 8) | data[offset + 3]
                                header_size = 4 
                            stop_page = 4 + ((ndef_len + header_size) // 4)
                            ndef_discovered = True
                        else:
                            stop_page = 132
                            ndef_discovered = True 
                except Exception as e:
                    logging.error(f"ACR122U: Read error at page {i}: {e}")
                    break
            return ACR122U_MIFARE_CARD_TYPE_NTAG, list(full_data)
        return None, None
 
    def _handle_channel_request(self, channel):
        target = self.clf.sense(nfc.clf.RemoteTarget('106A'), iterations=5, interval=0.1)
        if target:
            try:
                tag = nfc.tag.activate(self.clf, target)
                c_type, c_data = self._internal_read_dump(tag)
                if c_data:
                    logging.info(f"ACR122U: Physical tag found for channel {channel}")
                    self._notify(channel, ACR122U_OK, c_type, c_data)
                    self.clf.device.chipset.set_buzzer_and_led_to_default()
                    return
            except: pass

        if self._cached_card_data is not None:
            logging.info(f"ACR122U: Using saved tag data for channel {channel}")
            self._notify(channel, ACR122U_OK, self._cached_card_type, self._cached_card_data)
            self._cached_card_type = None
            self._cached_card_data = None
            self.clf.device.chipset.set_buzzer_and_led_to_default()
        else:
            logging.warning(f"ACR122U: No tag and no saved data for channel {channel}")
            self._notify(channel, ACR122U_CARD_READ_ERR)

    def _notify(self, ch, res, c_type=0, data=None):
        if self._cb and data is not None and len(data) >= 8:
            self.reactor.register_async_callback(
                lambda e: self._cb(ch, ACR122U_CARD_INFO_READ, res, c_type, data)
            )
        else:    
            logging.warning(f"ACR122U: Invalid data on channel {ch}")

    def request_read_card_info(self, channel):
        if 0 <= channel < ACR122U_CHANNEL_NUMS:
            self._read_req[channel] = True

    def request_clear_card_info(self, channel):
        if self._cb:
            self.reactor.register_async_callback(
                lambda e: self._cb(channel, ACR122U_CARD_INFO_CLEAR, ACR122U_OK, 0, None)
            )

    def register_cb_2_card_info_deal(self, cb):
        self._cb = cb

    def _handle_shutdown(self):
        self._run = False
        if self.clf: self.clf.close()

    def self_test(self, channel, times): pass
    def self_test_result(self): return True, 100, 100

def load_config(config):
    return ACR122UReader(config)