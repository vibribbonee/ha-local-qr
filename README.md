<img src="custom_components/local_qr/brand/icon.png" alt="" width="64" height="64" align="right">

# Local QR Codes

QR codes for Home Assistant dashboards, made inside Home Assistant. Nothing goes to an online QR service, so a guest Wi-Fi password or private link stays home.

[![Add to Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vibribbonee&repository=ha-local-qr&category=integration)

<img src="docs/wifi-card.png" alt="A guest Wi-Fi QR code on a dashboard" width="360">

## What you can make

- **Text or link**, or a template like `{{ states('sensor.party_link') }}`. The code updates when the text does.
- **Wi-Fi network**: scan to join without typing the password. Name and password can come from templates too.

Each code is an image entity, such as `image.guest_wi_fi`, for a Picture or Image card. It never exposes the text it encodes, so the password stays out of attributes and history. While the source is empty, the image is unavailable rather than showing an old code.

## Setup

1. Install with the button above and restart Home Assistant.
2. **Settings → Devices & services → Add integration → Local QR Codes.** Pick **Text or link** or **Wi-Fi network**.
3. Add the image to a dashboard. Change it later with **Configure**.

Replacing a QR web service such as `api.qrserver.com` in a template? Make a Local QR code with the same text and point the card at it.

## License

[MIT](LICENSE)
