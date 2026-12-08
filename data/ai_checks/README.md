# AI filing-check records

This folder starts empty. Each attempted check writes one timestamped JSON record named
`<TICKER>_<as_of>_<UTC timestamp>.json`. It includes failed attempts as well as accepted
answers. Filing source copies are kept in `sources/` when a live SEC download is necessary.

The newest record for the ticker and decision date controls the sizing status. Do not place
keys, passwords, or manually edited model answers here.
