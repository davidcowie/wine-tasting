# Raspberry Pi deployment ideas

The Raspberry Pi could serve the tasting app at an event without bringing a laptop. These are ideas to revisit; no deployment approach has been implemented yet.

## Travel router

Bring a small travel router and connect the Pi via Ethernet. Participants and the host connect to the router's Wi-Fi and open the app in their browsers.

- Provides a consistent local network at different venues.
- Can work without internet if the app's browser assets are bundled locally.
- Requires carrying and powering the router as well as the Pi.

## Pi-hosted Wi-Fi

Have the Pi provide the local Wi-Fi network itself. Participants connect directly to the Pi's network to use the app.

- Reduces the number of devices to carry.
- Check the Pi model's wireless capabilities and test simultaneous phone connections before relying on it.
- Consider how the host will access the app and retrieve event data afterward.

## Small touchscreen

A compact touchscreen could be useful for occasional local setup or troubleshooting. The official [Raspberry Pi Touch Display 2](https://www.raspberrypi.com/documentation/accessories/touch-display-2.html) comes in 5-, 7- and 10-inch versions and supports an on-screen keyboard.

- Check compatibility with the existing Pi model before buying.
- A display adds bulk and needs mounting and cabling.
- Consider it as a fallback if headless operation is inconvenient.

## App work to consider

- Start the app automatically when the Pi boots.
- Keep event data on persistent storage and provide an easy event export.
- Bundle CSS and JavaScript locally for offline use.
- Give participants a memorable local address or QR code.
- Test the chosen network setup with several phones before an event.

A phone hotspot is outside the preferred options for now.
