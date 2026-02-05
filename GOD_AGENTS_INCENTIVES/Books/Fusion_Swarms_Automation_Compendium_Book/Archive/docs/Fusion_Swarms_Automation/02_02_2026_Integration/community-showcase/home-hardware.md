# Home & Hardware

Physical device control, IoT integration, and hardware automation.

---

## Bambu 3D Printer Control

Control and troubleshoot BambuLab printers: status, jobs, camera, AMS, calibration, and more.

**Features:**
- Print status monitoring
- Camera feed access
- AMS (Auto Material System) control
- Calibration routines
- Error troubleshooting
- Remote pause/resume

**Install:**
```bash
fusion skill install bambu-control
```

**Available on:** FusionHub

---

## Vienna Transport (Wiener Linien)

Real-time departures, disruptions, elevator status, and routing for Vienna's public transport.

**Data:** Wiener Linien Open Data API  
**Features:**
- Station departure boards
- Route planning
- Service disruption alerts
- Elevator/station accessibility status
- Favorites and shortcuts

**Install:**
```bash
fusion skill install wiener-linien
```

**Available on:** FusionHub

---

## ParentPay School Meals

Automated UK school meal booking via ParentPay. Uses mouse coordinates for reliable table cell clicking.

**Workflow:**
1. Log into ParentPay
2. Navigate to meal booking
3. Select dates and meals
4. Confirm booking
5. Send confirmation to parent

**Note:** Requires browser automation due to lack of API

---

## R2 Upload (Send Me My Files)

Upload to Cloudflare R2/S3 and generate secure presigned download links. Perfect for remote Fusion instances.

**Commands:**
```bash
fusion r2 upload file.txt
# Returns: https://cdn.example.com/file.txt?token=...

fusion r2 share --expires 24h file.txt
```

**Use Case:** Share files from headless Fusion instances

---

## Related Documentation

- [Infrastructure & Deployment](./infrastructure-deployment.md)
- [Automation & Workflows](./automation-workflows.md)
- [Voice & Phone](./voice-phone.md)
