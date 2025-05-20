/**
 * Debug script for class reports
 * वर्गनिहाय अहवाल समस्या निराकरण स्क्रिप्ट
 * 
 * This script adds additional debug information for class reports
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log("Debug class report script loaded");
    
    // Add event listeners to class report form
    const classReportForm = document.getElementById('classReportForm');
    if (classReportForm) {
        classReportForm.addEventListener('submit', function(e) {
            // Original event is still processed, we're just adding more logs
            const standardFilter = document.getElementById('standardFilter');
            const divisionFilter = document.getElementById('divisionFilter');
            
            if (standardFilter && divisionFilter) {
                console.log("DEBUG: Class report selected - Standard:", standardFilter.value, 
                           "Division:", divisionFilter.value);
                
                // Analyze options
                const standardOptions = Array.from(standardFilter.options).map(opt => opt.value);
                console.log("DEBUG: Available standards:", standardOptions);
                
                const divisionOptions = Array.from(divisionFilter.options).map(opt => opt.value);
                console.log("DEBUG: Available divisions:", divisionOptions);
                
                // Check if the value is found in option list
                if (standardFilter.value) {
                    const isValidStandard = standardOptions.includes(standardFilter.value);
                    console.log("DEBUG: Is standard valid?", isValidStandard);
                }
                
                if (divisionFilter.value) {
                    const isValidDivision = divisionOptions.includes(divisionFilter.value);
                    console.log("DEBUG: Is division valid?", isValidDivision);
                }
            }
        });
    }
    
    // Enhance error handling for fetch
    const originalFetch = window.fetch;
    window.fetch = function(input, init) {
        const url = typeof input === 'string' ? input : input.url;
        
        // Only intercept class report API requests
        if (url.includes('/api/reports/class')) {
            console.log("DEBUG: Intercepted class report API request:", url);
            
            return originalFetch(input, init)
                .then(response => {
                    console.log("DEBUG: Class API response status:", response.status);
                    
                    // Clone the response to avoid consuming the body
                    const clonedResponse = response.clone();
                    
                    // Process the cloned response to log data
                    clonedResponse.json().then(data => {
                        console.log("DEBUG: Class API response data:", data);
                        if (data.length === 0) {
                            console.warn("DEBUG: Empty data returned from class API");
                        }
                    }).catch(err => {
                        console.error("DEBUG: Error parsing class API response:", err);
                    });
                    
                    return response;
                })
                .catch(error => {
                    console.error("DEBUG: Error in class report fetch:", error);
                    throw error;
                });
        }
        
        // For all other requests, use original fetch
        return originalFetch(input, init);
    };
});