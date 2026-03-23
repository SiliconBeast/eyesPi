"""
Bluetooth-based presence detection to suppress alerts when owner is home
"""

import subprocess
import os
from datetime import datetime, timedelta


class BluetoothPresenceDetector:
    def __init__(self):
        """
        Initialize Bluetooth presence detector
        
        Environment variable:
            OWNER_BT_DEVICES: Comma-separated list of device MAC addresses
                            Example: "AA:BB:CC:DD:EE:FF,11:22:33:44:55:66"
        """
        
        # Load owner device addresses from environment
        devices_str = os.getenv('OWNER_BT_DEVICES', '')
        self.owner_devices = [d.strip() for d in devices_str.split(',') if d.strip()]
        
        # Cache for presence detection
        self.last_check_time = None
        self.last_presence_status = False
        self.check_interval = 30  # Check every 30 seconds
        
        if self.owner_devices:
            print(f"✓ Bluetooth monitoring: {len(self.owner_devices)} device(s)")
            for i, device in enumerate(self.owner_devices, 1):
                print(f"   {i}. {device}")
        else:
            print("⚠️  No owner Bluetooth devices configured")
            print("   Set OWNER_BT_DEVICES environment variable")
            print("   Example: export OWNER_BT_DEVICES='AA:BB:CC:DD:EE:FF'")
    
    def _check_device_presence(self, mac_address):
        """
        Check if a Bluetooth device is present/reachable
        
        Args:
            mac_address: MAC address of device (format: AA:BB:CC:DD:EE:FF)
            
        Returns:
            present: Boolean indicating if device is reachable
        """
        
        try:
            # Use l2ping to check if device is nearby (requires sudo/permissions)
            # Alternative: use bluetoothctl for scanning
            result = subprocess.run(
                ['l2ping', '-c', '1', '-t', '2', mac_address],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
            
        except subprocess.TimeoutExpired:
            return False
        except FileNotFoundError:
            # l2ping not available, try hcitool
            return self._check_with_hcitool(mac_address)
        except Exception as e:
            print(f"Bluetooth check error: {e}")
            return False
    
    def _check_with_hcitool(self, mac_address):
        """
        Alternative method using hcitool
        
        Args:
            mac_address: MAC address of device
            
        Returns:
            present: Boolean indicating if device is reachable
        """
        
        try:
            result = subprocess.run(
                ['hcitool', 'name', mac_address],
                capture_output=True,
                timeout=5
            )
            # If we get a name back, device is present
            return result.returncode == 0 and len(result.stdout) > 0
            
        except Exception:
            return False
    
    def is_owner_present(self):
        """
        Check if any owner device is present
        Uses caching to avoid excessive Bluetooth checks
        
        Returns:
            present: Boolean indicating if owner is home
        """
        
        # Return False if no devices configured
        if not self.owner_devices:
            return False
        
        # Use cached result if recent enough
        current_time = datetime.now()
        if self.last_check_time:
            time_since_check = (current_time - self.last_check_time).total_seconds()
            if time_since_check < self.check_interval:
                return self.last_presence_status
        
        # Perform fresh check
        print(f"[{current_time.strftime('%H:%M:%S')}] Checking Bluetooth presence...")
        
        for device in self.owner_devices:
            if self._check_device_presence(device):
                print(f"  ✓ Owner device detected: {device}")
                self.last_presence_status = True
                self.last_check_time = current_time
                return True
        
        print("  ✗ No owner devices detected")
        self.last_presence_status = False
        self.last_check_time = current_time
        return False
    
    def get_device_info(self):
        """
        Get information about configured devices
        
        Returns:
            info: Dictionary with device information
        """
        
        return {
            'configured_devices': len(self.owner_devices),
            'devices': self.owner_devices,
            'last_check': self.last_check_time,
            'owner_present': self.last_presence_status
        }
