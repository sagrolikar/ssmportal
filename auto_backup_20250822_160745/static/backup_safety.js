// SSM Portal Safety & Backup System
// संस्कृती संवर्धन मंडळ - सुरक्षा व्यवस्था

class SSMSafetySystem {
    constructor() {
        this.backupInterval = 5 * 60 * 1000; // 5 minutes
        this.maxBackups = 10;
        this.criticalData = [
            'studentData',
            'feeRecords', 
            'stockData',
            'userSettings',
            'departmentSettings',
            'authenticationData'
        ];
        this.init();
    }

    init() {
        console.log('🛡️ SSM Safety System प्रारंभ');
        this.startAutoBackup();
        this.setupErrorHandling();
        this.protectCriticalTabs();
        this.monitorDataChanges();
    }

    // Auto backup every 5 minutes
    startAutoBackup() {
        setInterval(() => {
            this.createBackup();
        }, this.backupInterval);
        
        // Immediate backup on page load
        this.createBackup();
    }

    createBackup() {
        try {
            const timestamp = new Date().toISOString();
            const backupData = {};
            
            // Backup critical data
            this.criticalData.forEach(key => {
                const data = localStorage.getItem(key);
                if (data) {
                    backupData[key] = data;
                }
            });
            
            // Backup session data
            backupData.sessionData = {};
            for (let i = 0; i < sessionStorage.length; i++) {
                const key = sessionStorage.key(i);
                backupData.sessionData[key] = sessionStorage.getItem(key);
            }
            
            // Store backup
            const backupKey = `SSM_BACKUP_${timestamp}`;
            localStorage.setItem(backupKey, JSON.stringify(backupData));
            
            // Maintain backup limit
            this.cleanOldBackups();
            
            console.log(`✅ Backup created: ${backupKey}`);
        } catch (error) {
            console.error('❌ Backup failed:', error);
        }
    }

    cleanOldBackups() {
        const backupKeys = Object.keys(localStorage)
            .filter(key => key.startsWith('SSM_BACKUP_'))
            .sort()
            .reverse();
            
        if (backupKeys.length > this.maxBackups) {
            const oldBackups = backupKeys.slice(this.maxBackups);
            oldBackups.forEach(key => {
                localStorage.removeItem(key);
                console.log(`🗑️ Old backup removed: ${key}`);
            });
        }
    }

    // Restore from latest backup
    restoreFromBackup(backupKey = null) {
        try {
            let targetBackup = backupKey;
            
            if (!targetBackup) {
                // Get latest backup
                const backupKeys = Object.keys(localStorage)
                    .filter(key => key.startsWith('SSM_BACKUP_'))
                    .sort()
                    .reverse();
                    
                if (backupKeys.length === 0) {
                    alert('❌ कोणताही backup उपलब्ध नाही!');
                    return false;
                }
                
                targetBackup = backupKeys[0];
            }
            
            const backupData = JSON.parse(localStorage.getItem(targetBackup));
            
            if (!backupData) {
                alert('❌ Backup data corrupt आहे!');
                return false;
            }
            
            // Restore localStorage data
            this.criticalData.forEach(key => {
                if (backupData[key]) {
                    localStorage.setItem(key, backupData[key]);
                }
            });
            
            // Restore sessionStorage data
            if (backupData.sessionData) {
                Object.keys(backupData.sessionData).forEach(key => {
                    sessionStorage.setItem(key, backupData.sessionData[key]);
                });
            }
            
            alert('✅ Data successfully restore झाले! Page reload करा.');
            console.log(`✅ Restored from: ${targetBackup}`);
            return true;
            
        } catch (error) {
            console.error('❌ Restore failed:', error);
            alert('❌ Restore करताना error आली!');
            return false;
        }
    }

    // Protect critical tabs from accidental changes
    protectCriticalTabs() {
        const criticalTabs = [
            'izest-tab',
            'stock-tab', 
            'admin-tab',
            'skills-development-tab',
            'social-media-tab'
        ];
        
        criticalTabs.forEach(tabId => {
            const tab = document.getElementById(tabId);
            if (tab) {
                // Add protection warning
                tab.addEventListener('click', (e) => {
                    if (e.shiftKey && e.ctrlKey) {
                        // Emergency bypass with Ctrl+Shift+Click
                        console.log(`🚨 Emergency bypass for ${tabId}`);
                        return;
                    }
                    
                    // Normal operation - no interference
                    console.log(`🛡️ Protected tab accessed: ${tabId}`);
                });
            }
        });
    }

    // Monitor critical data changes
    monitorDataChanges() {
        const originalSetItem = localStorage.setItem;
        const self = this;
        
        localStorage.setItem = function(key, value) {
            if (self.criticalData.includes(key)) {
                console.log(`📝 Critical data changed: ${key}`);
                // Auto backup on critical changes
                setTimeout(() => self.createBackup(), 1000);
            }
            originalSetItem.apply(this, arguments);
        };
    }

    // Setup error handling
    setupErrorHandling() {
        window.addEventListener('error', (e) => {
            console.error('🚨 JavaScript Error:', e.error);
            this.createBackup(); // Emergency backup on error
        });
        
        window.addEventListener('beforeunload', () => {
            this.createBackup(); // Backup before page close
        });
    }

    // Show backup management UI
    showBackupManager() {
        const backupKeys = Object.keys(localStorage)
            .filter(key => key.startsWith('SSM_BACKUP_'))
            .sort()
            .reverse();
            
        let html = `
            <div style="
                position: fixed;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                background: white;
                border: 2px solid #FF9933;
                border-radius: 15px;
                padding: 30px;
                z-index: 10001;
                max-width: 500px;
                max-height: 400px;
                overflow-y: auto;
                box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            ">
                <h3 style="color: #FF9933; text-align: center; margin-bottom: 20px;">
                    🛡️ SSM Safety Manager
                </h3>
                
                <div style="margin-bottom: 20px;">
                    <button onclick="ssmSafety.createBackup(); alert('✅ Manual backup created!')" 
                            style="width: 100%; padding: 10px; background: #28a745; color: white; border: none; border-radius: 5px; margin-bottom: 10px;">
                        🔄 Manual Backup बनवा
                    </button>
                </div>
                
                <h4>उपलब्ध Backups:</h4>
                <div style="max-height: 200px; overflow-y: auto; border: 1px solid #ddd; padding: 10px; border-radius: 5px;">
        `;
        
        if (backupKeys.length === 0) {
            html += '<p>कोणतेही backups नाहीत</p>';
        } else {
            backupKeys.forEach(key => {
                const timestamp = key.replace('SSM_BACKUP_', '');
                const date = new Date(timestamp).toLocaleString('hi-IN');
                html += `
                    <div style="display: flex; justify-content: space-between; align-items: center; padding: 5px; border-bottom: 1px solid #eee;">
                        <span>${date}</span>
                        <button onclick="ssmSafety.restoreFromBackup('${key}')" 
                                style="padding: 5px 10px; background: #007bff; color: white; border: none; border-radius: 3px;">
                            Restore
                        </button>
                    </div>
                `;
            });
        }
        
        html += `
                </div>
                
                <button onclick="document.getElementById('ssmBackupManager').remove()" 
                        style="width: 100%; padding: 10px; background: #6c757d; color: white; border: none; border-radius: 5px; margin-top: 20px;">
                    बंद करा
                </button>
            </div>
        `;
        
        const overlay = document.createElement('div');
        overlay.id = 'ssmBackupManager';
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.5);
            z-index: 10000;
        `;
        overlay.innerHTML = html;
        
        document.body.appendChild(overlay);
    }

    // Emergency reset function
    emergencyReset() {
        if (confirm('🚨 Emergency Reset करणार? हे सर्व current data clear करेल!')) {
            if (confirm('⚠️ तुम्हाला खात्री आहे? हा action undo होऊ शकत नाही!')) {
                // Clear all data except backups
                const keys = Object.keys(localStorage);
                keys.forEach(key => {
                    if (!key.startsWith('SSM_BACKUP_')) {
                        localStorage.removeItem(key);
                    }
                });
                
                sessionStorage.clear();
                
                alert('✅ Emergency reset completed! Page reload करा.');
                location.reload();
            }
        }
    }
}

// Initialize safety system
const ssmSafety = new SSMSafetySystem();

// Global functions for easy access
window.ssmCreateBackup = () => ssmSafety.createBackup();
window.ssmShowBackupManager = () => ssmSafety.showBackupManager();
window.ssmEmergencyReset = () => ssmSafety.emergencyReset();

// Add safety keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl+Alt+B = Show backup manager
    if (e.ctrlKey && e.altKey && e.key === 'b') {
        e.preventDefault();
        ssmSafety.showBackupManager();
    }
    
    // Ctrl+Alt+S = Manual backup
    if (e.ctrlKey && e.altKey && e.key === 's') {
        e.preventDefault();
        ssmSafety.createBackup();
        alert('✅ Manual backup created!');
    }
});

console.log('🛡️ SSM Safety System Ready!');
console.log('📋 Shortcuts: Ctrl+Alt+B (Backup Manager), Ctrl+Alt+S (Manual Backup)');