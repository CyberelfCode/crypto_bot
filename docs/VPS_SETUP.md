# VPS Setup Guide for BiBoBot UI

## Quick Setup

### 1. Start the Bot with UI

```bash
python bot_with_ui.py
```

The bot will automatically detect your server IP and display it:
```
Web UI will be available at:
  - Local:  http://localhost:5000
  - Remote: http://69.62.106.138:5000
```

### 2. Open Firewall Port

**Ubuntu/Debian (UFW):**
```bash
sudo ufw allow 5000/tcp
sudo ufw reload
```

**CentOS/RHEL (firewalld):**
```bash
sudo firewall-cmd --permanent --add-port=5000/tcp
sudo firewall-cmd --reload
```

**Generic iptables:**
```bash
sudo iptables -A INPUT -p tcp --dport 5000 -j ACCEPT
sudo iptables-save
```

### 3. Access from Your Browser

Open your browser and navigate to:
```
http://your-server-ip:5000
```

Replace `your-server-ip` with the IP shown when the bot starts.

## Using a Different Port

If port 5000 is already in use or blocked, use a different port:

```bash
# Set environment variable
export UI_PORT=8080

# Or add to .env file
echo "UI_PORT=8080" >> .env

# Then start bot
python bot_with_ui.py
```

Common alternative ports: `8080`, `3000`, `8888`, `9000`

## Security Considerations

### Basic Security (Development/Testing)

The current setup is suitable for development and testing. For production:

1. **Use a reverse proxy** (nginx/Apache) with SSL:
   ```nginx
   server {
       listen 443 ssl;
       server_name your-domain.com;
       
       ssl_certificate /path/to/cert.pem;
       ssl_certificate_key /path/to/key.pem;
       
       location / {
           proxy_pass http://localhost:5000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

2. **Add authentication** - Consider adding basic auth or API keys

3. **Restrict access** - Use firewall rules to limit access to specific IPs:
   ```bash
   sudo ufw allow from YOUR_IP to any port 5000
   ```

## Troubleshooting

### Can't access from browser

1. **Check firewall**: Ensure port is open
   ```bash
   sudo ufw status
   ```

2. **Check if bot is running**:
   ```bash
   ps aux | grep bot_with_ui
   ```

3. **Check port is listening**:
   ```bash
   netstat -tuln | grep 5000
   # or
   ss -tuln | grep 5000
   ```

4. **Test locally first**:
   ```bash
   curl http://localhost:5000/api/status
   ```

### Port already in use

If you see "Address already in use":
```bash
# Find what's using the port
sudo lsof -i :5000
# or
sudo netstat -tulpn | grep 5000

# Kill the process or use a different port
export UI_PORT=8080
```

### Connection refused

- Ensure the bot is actually running
- Check firewall rules
- Verify the IP address is correct
- Try accessing from the server itself: `curl http://localhost:5000`

## Running as a Service

To run the bot as a systemd service:

```bash
sudo nano /etc/systemd/system/bibobot-ui.service
```

Add:
```ini
[Unit]
Description=BiBoBot Trading Bot with UI
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/bibobot
Environment="PATH=/root/bibobot/venv/bin"
ExecStart=/root/bibobot/venv/bin/python /root/bibobot/bot_with_ui.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable bibobot-ui
sudo systemctl start bibobot-ui
sudo systemctl status bibobot-ui
```

