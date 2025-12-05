# Polling Interval Configuration

## Default Setting
The dashboard polls for updates every **3 seconds** by default.

## Where to Adjust

### Option 1: Via Dashboard UI (Recommended)
1. Open the dashboard in your browser
2. Look at the top-right corner of the header
3. You'll see an "Update:" control with a number input
4. Change the value (1-60 seconds) and press Enter
5. The setting is saved in your browser's localStorage and persists across sessions

### Option 2: In Code (Default Value)

**File:** `ui/app.js`

**Line 5:** Default interval variable
```javascript
let updateIntervalMs = 3000; // Default: 3 seconds (can be adjusted via UI)
```

Change `3000` to your desired milliseconds:
- 1000 = 1 second
- 2000 = 2 seconds
- 3000 = 3 seconds (default)
- 5000 = 5 seconds
- 10000 = 10 seconds

### Option 3: Browser Console

Open browser console (F12) and run:
```javascript
changeUpdateInterval(5); // Set to 5 seconds
```

## How It Works

1. **Default**: Set in `ui/app.js` line 5 (`updateIntervalMs = 3000`)
2. **Saved Preference**: Stored in browser localStorage as `bibobot_update_interval`
3. **UI Control**: Located in `ui/index.html` header section
4. **Update Logic**: Functions in `ui/app.js`:
   - `startUpdates()` - Initializes with saved or default interval
   - `restartUpdateInterval()` - Restarts polling with new interval
   - `changeUpdateInterval(seconds)` - Changes and saves interval
   - `updateIntervalDisplay()` - Updates UI display

## Code Locations

- **Default value**: `ui/app.js:5`
- **UI control**: `ui/index.html:14-20` (in header)
- **Event handler**: `ui/app.js:8-25` (DOMContentLoaded)
- **Update functions**: `ui/app.js:29-56`
- **CSS styling**: `ui/styles.css:56-95` (.update-interval-control)

## Notes

- Minimum interval: 1 second
- Maximum interval: 60 seconds
- Setting persists in browser localStorage
- Changes take effect immediately
- Each browser/device has its own saved preference

