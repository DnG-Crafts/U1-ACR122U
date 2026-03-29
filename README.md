# U1-ACR122U
Adding ACR122U to the Snapmaker U1


This script allows you to use the acr122u reader on the Snapmaker U1.<br>
You can tap a tag and then load a filament into any one of the 4 slots and the filament information will be provided to that slot.<br><br>
This is useful if you want to use dry boxes to hold the filament instead of the open air side spools on the U1

<br><br>


To use this you must install this version of the <a href=https://github.com/DnG-Crafts/SnapmakerU1-Extended-Firmware/releases>extended firmware</a><br>
The original version provided by <a href=https://github.com/paxx12>paxx12</a> does not have the edits required to run this script.<br>

The extended firmware adds many features and fixes which you can read about <a href=https://snapmakeru1-extended-firmware.pages.dev/>HERE</a>

<br>

[![https://www.youtube.com/watch?v=enRbmfpgYnw](https://img.youtube.com/vi/enRbmfpgYnw/0.jpg)](https://www.youtube.com/watch?v=enRbmfpgYnw)

https://www.youtube.com/watch?v=enRbmfpgYnw<br>

<br><br>

# RFID Tags

You can use NTAG 215 and 216 rfid tags for this mod.
<br>
App to write rfid tags for the U1:  <a href=https://github.com/DnG-Crafts/U1-RFID>U1-RFID - Github</a>
<br>

The android app is available on google play<br>
<a href="https://play.google.com/store/apps/details?id=dngsoftware.u1rfid&hl=en"><img src=https://github.com/DnG-Crafts/U1-Ace/blob/main/images/gp.webp width="20%" height="20%"></a>

<br><br>


# Enable ACR122u Mod

To enable the mod use a web brower and navigate to `http://PRINTER-IP/firmware-config/` and you will find the `ACR122u Mod` option<br><br>
<img src=https://github.com/DnG-Crafts/U1-ACR122U/blob/main/images/acr122_option.png width="70%" height="70%">

<br><br>


# Klipper settings

These are the default config values found in `/extended/mods/acr122u_reader.cfg`, you do not need to modify these unless there is an issue.

```
[acr122u_reader]


# this value is in minutes for the script to hold the last tapped tag in memory
# if a tag is loaded in memory and you tap a new tag the new tag will be held in memory
# so this value does not need to be changed

tag_expiry: 5



# these are the device id values for the acr122u and should not need to be changed

usb_vendor_id: 1839
usb_product_id: 8704

```
<br><br>




## Thankyou

Thankyou to the following people

<a href=https://github.com/paxx12>paxx12</a> for the extended firmware enabling the ability to mod the U1<br>
https://github.com/paxx12/SnapmakerU1-Extended-Firmware
<br><br>