# 🛠️ Complete Setup Guide
### Samsung Galaxy Watch 5 Pro Development — Zero Experience Welcome!

---

## Part 1: Setting Up Your Watch for Development

Before you can install anything, you need to unlock **Developer Mode** on your watch.

### Step 1 — Enable Developer Mode on Watch
1. On your watch, swipe down → tap **Settings** (gear icon)
2. Scroll down → tap **About watch**
3. Tap **Software** → find **Software version**
4. **Tap "Software version" 5 times rapidly** — you'll see "Developer mode enabled!"
5. Go back to Settings → scroll to **Developer options** (now visible)
6. Turn on **ADB debugging** and **Debug over Wi-Fi**

### Step 2 — Connect Watch to Computer (Wi-Fi)
1. On watch: **Settings → Developer options → Wireless debugging**
2. Note the **IP address** shown (e.g., `192.168.1.42:5555`)
3. Keep this screen open while connecting

---

## Part 2: Watch Face Studio Setup

### Install Watch Face Studio
1. Go to: https://developer.samsung.com/watch-face-studio/download.html
2. Download for your OS (Windows or Mac)
3. Install and open it

### Connect Your Watch to Watch Face Studio
1. In Watch Face Studio, click **Run on Device** button (▶ icon)
2. Click **Add Device** → enter the IP address from your watch
3. Click **Connect** — your watch should appear!

### Open a Watch Face Project
1. In Watch Face Studio: **File → Open Project**
2. Navigate to this folder: `galaxy-watch/watch-faces/01-minimalist/`
3. Open `project.wfs`
4. The face will appear in the preview
5. Click **Run on Device** to see it on your wrist!

---

## Part 3: Android Studio Setup (For Apps)

### Install Android Studio
1. Download from: https://developer.android.com/studio
2. Run the installer — use all default settings
3. On first launch, let it download the Android SDK (this takes ~10 minutes)

### Install Wear OS SDK
1. In Android Studio: **Tools → SDK Manager**
2. Click **SDK Platforms** tab
3. Check **Android 13 (API 33)** and **Android 12L (API 32)**
4. Click **Apply** → **OK** → let it download

### Open an App Project
1. In Android Studio: **File → Open**
2. Navigate to e.g.: `galaxy-watch/apps/hydration-tracker/`
3. Click **OK** — Android Studio will sync the project (1–2 minutes)

### Connect Your Watch to Android Studio
1. Enable Wi-Fi debugging on watch (Step 2 above)
2. In Android Studio: **Tools → Device Manager**
3. Click **+** → **Pair Devices Using Wi-Fi**
4. Scan the QR code shown on your watch
5. Your watch appears in the device list!

### Run an App on Your Watch
1. Select your watch from the device dropdown (top right)
2. Click the green **▶ Run** button
3. Watch your watch — the app installs and opens! 🎉

---

## Part 4: Publish to Galaxy Store (Optional Later)

When you're happy with your creation:
1. Create a Samsung Developer account: https://developer.samsung.com/
2. Sign up for Galaxy Store Seller: https://seller.samsungapps.com/
3. In Watch Face Studio: **Build → Export** → generates an `.aab` file
4. Upload to Galaxy Store seller portal

---

## 🆘 Common Issues

| Problem | Solution |
|---------|----------|
| Watch won't connect | Make sure watch and computer are on same Wi-Fi network |
| "ADB not found" error | Reinstall Android Studio with default settings |
| App crashes on install | Check Android Studio's Logcat for red error messages |
| Watch Face won't load | Ensure Watch Face Studio version is 1.5 or newer |
| Build fails | Try **Build → Clean Project**, then build again |

---

## 💡 Tips for Beginners

- **Save often** in Watch Face Studio (Ctrl+S / Cmd+S)
- **The emulator** in Android Studio lets you test without a real watch
- **Start small** — get one thing working before adding features
- **Galaxy Watch 5 Pro screen is 450×450 pixels** — design at that size
- The **Samsung Developer Forum** has helpful people if you get stuck

---

*Once your tools are set up, head to any `watch-faces/` or `apps/` folder to get started!*
