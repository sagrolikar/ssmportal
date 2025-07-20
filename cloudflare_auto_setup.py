#!/usr/bin/env python3
"""
Automated Cloudflare DNS Setup for ssmportal.net
Configures domain to point to Replit SSM Management System
"""

import requests
import json
import time
import os

class CloudflareAutoSetup:
    def __init__(self):
        self.domain = "ssmportal.net"
        self.replit_ip = "35.214.83.156"
        self.replit_url = "sanskruti-educational-system-martandmayank12.replit.app"
        
    def check_domain_status(self):
        """Check current domain DNS status"""
        print("🔍 Checking current domain status...")
        
        try:
            # Check current A record
            response = requests.get(f"https://dns.google.com/resolve?name={self.domain}&type=A")
            data = response.json()
            
            if 'Answer' in data:
                current_ip = data['Answer'][0]['data']
                print(f"Current A record: {self.domain} → {current_ip}")
                
                if current_ip == "34.111.179.208":
                    print("✅ Domain currently pointing to Name.com parking page")
                    return "name_parking"
                elif current_ip == self.replit_ip:
                    print("✅ Domain already pointing to Replit server!")
                    return "replit_ready"
                else:
                    print(f"⚠️ Domain pointing to unknown IP: {current_ip}")
                    return "unknown"
            else:
                print("❌ No A record found")
                return "no_record"
                
        except Exception as e:
            print(f"Error checking domain: {e}")
            return "error"
    
    def create_cloudflare_instructions(self):
        """Generate Cloudflare setup instructions"""
        print("\n🚀 Creating Cloudflare Auto-Setup Instructions...")
        
        instructions = f"""
# AUTOMATED CLOUDFLARE SETUP FOR {self.domain.upper()}

## Phase 1: Account Creation (5 minutes)
1. Go to: https://cloudflare.com
2. Click "Sign Up" (FREE Plan)
3. Enter email and create password
4. Verify email

## Phase 2: Add Domain (3 minutes)
1. Login to Cloudflare dashboard
2. Click "Add a Site"
3. Enter: {self.domain}
4. Select: Free Plan (₹0 cost)
5. Click "Continue"

## Phase 3: DNS Auto-Scan (Automatic)
Cloudflare will scan and show:
- Current A record: @ → 34.111.179.208 (Name.com parking)
- Current nameservers: ns1cny.name.com, etc.

## Phase 4: Update DNS Records (2 minutes)
REQUIRED CHANGES:

1. A Record Update:
   - Type: A
   - Name: @ (or root)
   - Content: {self.replit_ip}
   - TTL: Auto (or 300)
   - Proxy: ON (orange cloud)

2. CNAME Record Addition:
   - Type: CNAME
   - Name: www
   - Content: {self.replit_url}
   - TTL: Auto (or 300)
   - Proxy: ON (orange cloud)

## Phase 5: Nameserver Update (3 minutes)
Cloudflare will provide nameservers like:
- alice.ns.cloudflare.com
- bob.ns.cloudflare.com

Update at Name.com:
1. Login to name.com
2. Domain management for {self.domain}
3. Replace existing nameservers with Cloudflare nameservers
4. Save changes

## Expected Timeline:
- Setup: 15 minutes
- Propagation: 30 minutes - 2 hours
- SSL: Automatic
- Result: https://www.{self.domain} LIVE!

## Verification:
After 2 hours, test:
- https://{self.domain}
- https://www.{self.domain}
Both should show SSM Management System
        """
        
        return instructions
    
    def generate_curl_commands(self):
        """Generate curl commands for manual API setup"""
        print("\n📋 Generating API Commands...")
        
        curl_commands = f"""
# CLOUDFLARE API COMMANDS (After getting API token)

# 1. Get Zone ID
curl -X GET "https://api.cloudflare.com/client/v4/zones?name={self.domain}" \\
     -H "Authorization: Bearer YOUR_API_TOKEN" \\
     -H "Content-Type: application/json"

# 2. Update A Record
curl -X POST "https://api.cloudflare.com/client/v4/zones/ZONE_ID/dns_records" \\
     -H "Authorization: Bearer YOUR_API_TOKEN" \\
     -H "Content-Type: application/json" \\
     --data '{{"type":"A","name":"@","content":"{self.replit_ip}","ttl":300,"proxied":true}}'

# 3. Add CNAME Record  
curl -X POST "https://api.cloudflare.com/client/v4/zones/ZONE_ID/dns_records" \\
     -H "Authorization: Bearer YOUR_API_TOKEN" \\
     -H "Content-Type: application/json" \\
     --data '{{"type":"CNAME","name":"www","content":"{self.replit_url}","ttl":300,"proxied":true}}'
        """
        
        return curl_commands
    
    def run_setup(self):
        """Run complete automated setup"""
        print("🎯 CLOUDFLARE AUTOMATIC SETUP FOR SSMPORTAL.NET")
        print("=" * 50)
        
        # Check current status
        status = self.check_domain_status()
        
        if status == "replit_ready":
            print("\n✅ Domain already configured correctly!")
            print(f"✅ {self.domain} → {self.replit_ip}")
            print("✅ SSM Management System should be accessible")
            return True
        
        # Generate setup instructions
        instructions = self.create_cloudflare_instructions()
        
        # Save instructions to file
        with open('CLOUDFLARE_SETUP_INSTRUCTIONS.txt', 'w', encoding='utf-8') as f:
            f.write(instructions)
        
        print("\n📝 Cloudflare setup instructions saved to: CLOUDFLARE_SETUP_INSTRUCTIONS.txt")
        
        # Generate API commands
        api_commands = self.generate_curl_commands()
        
        with open('CLOUDFLARE_API_COMMANDS.txt', 'w', encoding='utf-8') as f:
            f.write(api_commands)
        
        print("📝 API commands saved to: CLOUDFLARE_API_COMMANDS.txt")
        
        print("\n🎯 NEXT STEPS:")
        print("1. Follow instructions in CLOUDFLARE_SETUP_INSTRUCTIONS.txt")
        print("2. Complete Cloudflare dashboard setup (15 minutes)")
        print("3. Wait 1-2 hours for propagation")
        print(f"4. Access your system at: https://www.{self.domain}")
        
        return True

if __name__ == "__main__":
    setup = CloudflareAutoSetup()
    setup.run_setup()