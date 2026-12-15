<img src="custom_components/local_qr/brand/icon.png" alt="" width="64" height="64" align="right">

# Local QR Codes

QR codes for Home Assistant dashboards, drawn inside Home Assistant. Nothing is sent to an online QR service, so a guest Wi-Fi password or a private link stays in your home.

[![Add to Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vibribbonee&repository=ha-local-qr&category=integration)

## What you can make

- **Text or link:** any text, or a template such as `{{ states('sensor.party_link') }}`. The code redraws when the text changes.
- **Wi-Fi network:** phones that scan it join the network without typing the password. The network name and password can be plain text or templates that read them from a sensor.

Each QR code is an image entity, for example `image.guest_wi_fi`, to show with a Picture or Image card. The entity never exposes the text it encodes, so a Wi-Fi password does not appear in its attributes or history. While the source is empty or unavailable, the image is unavailable instead of showing a stale code.

## Setup

1. Install with the button above (or add the custom repository in the Marketplace, category Integration) and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → Local QR Codes**, choose **Text or link** or **Wi-Fi network**, and fill it in.
3. Add the image entity to a dashboard. Use **Configure** on the entry to change what it encodes.

## Replacing a QR service template

If a template image builds its URL with a QR web service, for example `https://api.qrserver.com/v1/create-qr-code/?data=...`, the encoded text is sent to that service on every refresh. Create a Local QR code with the same text instead, point your card at the new image entity, and remove the old template.

## Contributing

Pull requests are welcome. Describe the change and how you tested it.

## License

[MIT](LICENSE)
