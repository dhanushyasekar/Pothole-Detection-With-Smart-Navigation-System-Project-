let map;
let potholeData = [];
let potholeLayerGroup;
let routeLayers = [];
let currentRoutes = [];
let safestRouteIndex = null;

function initMap() {
    map = L.map("routeMap").setView([11.0168, 76.9558], 13);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "© OpenStreetMap contributors"
    }).addTo(map);

    potholeLayerGroup = L.layerGroup().addTo(map);

    loadPotholes();
}

async function loadPotholes() {
    try {
        const response = await fetch("/api/potholes");
        potholeData = await response.json();

        renderPotholes();
        updateSummaryCards();

        const bounds = potholeLayerGroup.getBounds();
        if (bounds.isValid()) {
            map.fitBounds(bounds, { padding: [20, 20] });
        }
    } catch (error) {
        console.error("Error loading potholes:", error);
    }
}

function renderPotholes() {
    potholeLayerGroup.clearLayers();

    potholeData.forEach((pothole) => {
        const lat = parseFloat(pothole.latitude);
        const lng = parseFloat(pothole.longitude);

        if (isNaN(lat) || isNaN(lng)) return;

        let color = "green";
        if (pothole.severity === "medium") color = "#eab308";
        if (pothole.severity === "high") color = "red";

        const marker = L.circleMarker([lat, lng], {
            radius: 8,
            color: color,
            fillColor: color,
            fillOpacity: 0.9,
            weight: 2
        });

        marker.bindPopup(`
            <div style="min-width:220px;">
                <strong>Location:</strong> ${pothole.location_text || "-"}<br>
                <strong>Severity:</strong> ${capitalize(pothole.severity)}<br>
                <strong>Status:</strong> ${capitalize(pothole.status || "pending")}<br>
                <strong>Date:</strong> ${pothole.reported_date || "-"}<br>
                <strong>Time:</strong> ${pothole.reported_time || "-"}<br>
                <strong>Description:</strong> ${pothole.description || "-"}
            </div>
        `);

        marker.addTo(potholeLayerGroup);
    });
}

function updateSummaryCards() {
    const total = potholeData.length;
    const high = potholeData.filter(p => p.severity === "high").length;
    const medium = potholeData.filter(p => p.severity === "medium").length;
    const low = potholeData.filter(p => p.severity === "low").length;

    document.getElementById("totalCount").textContent = total;
    document.getElementById("highCount").textContent = high;
    document.getElementById("mediumCount").textContent = medium;
    document.getElementById("lowCount").textContent = low;
}

async function geocodeLocation(query) {
    const url = `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(query)}`;

    const response = await fetch(url, {
        headers: {
            "Accept": "application/json"
        }
    });

    const data = await response.json();

    if (!data || data.length === 0) {
        throw new Error(`Location not found: ${query}`);
    }

    return {
        lat: parseFloat(data[0].lat),
        lon: parseFloat(data[0].lon),
        display_name: data[0].display_name
    };
}

async function searchRoute() {
    const startText = document.getElementById("startLocation").value.trim();
    const endText = document.getElementById("endLocation").value.trim();

    if (!startText || !endText) {
        alert("Please enter both start and destination locations.");
        return;
    }

    try {
        clearRouteLayersOnly();

        const start = await geocodeLocation(startText);
        const end = await geocodeLocation(endText);

        const routeUrl = `https://router.project-osrm.org/route/v1/driving/${start.lon},${start.lat};${end.lon},${end.lat}?overview=full&geometries=geojson&alternatives=true&steps=false`;

        const response = await fetch(routeUrl);
        const data = await response.json();

        if (!data.routes || data.routes.length === 0) {
            alert("No route found.");
            return;
        }

        currentRoutes = data.routes;
        drawAllRoutes();
        updateWarningAndSaferRouteButton();

    } catch (error) {
        console.error(error);
        alert("Unable to search route. Please check the location names.");
    }
}

function drawAllRoutes() {
    const allBounds = [];

    currentRoutes.forEach((route, index) => {
        const routeCoords = route.geometry.coordinates.map(coord => [coord[1], coord[0]]);
        const riskLevel = getRouteRisk(routeCoords);

        let routeColor = "blue";
        let routeLabel = "Normal Route";

        if (index === 0) {
            routeColor = "blue";
            routeLabel = "Normal Route";
        } else {
            if (riskLevel === "high") {
                routeColor = "red";
                routeLabel = "High Severity Route";
            } else if (riskLevel === "medium") {
                routeColor = "#eab308";
                routeLabel = "Medium Severity Route";
            } else {
                routeColor = "green";
                routeLabel = "Low Severity Route";
            }
        }

        const polyline = L.polyline(routeCoords, {
            color: routeColor,
            weight: index === 0 ? 6 : 5,
            opacity: 0.85,
            dashArray: index === 0 ? null : "8, 6"
        }).addTo(map);

        polyline.bindPopup(`
            <strong>${routeLabel}</strong><br>
            Distance: ${(route.distance / 1000).toFixed(2)} km<br>
            Duration: ${Math.round(route.duration / 60)} mins
        `);

        routeLayers.push(polyline);
        allBounds.push(...routeCoords);
    });

    if (allBounds.length > 0) {
        map.fitBounds(allBounds, { padding: [20, 20] });
    }
}

function getRouteRisk(routeCoords) {
    let hasHigh = false;
    let hasMedium = false;
    let hasLow = false;

    potholeData.forEach((pothole) => {
        const lat = parseFloat(pothole.latitude);
        const lng = parseFloat(pothole.longitude);

        if (isNaN(lat) || isNaN(lng)) return;

        const near = isPointNearRoute([lat, lng], routeCoords, 80);

        if (near) {
            if (pothole.severity === "high") hasHigh = true;
            else if (pothole.severity === "medium") hasMedium = true;
            else if (pothole.severity === "low") hasLow = true;
        }
    });

    if (hasHigh) return "high";
    if (hasMedium) return "medium";
    if (hasLow) return "low";
    return "low";
}

function updateWarningAndSaferRouteButton() {
    const warningBox = document.getElementById("warningBox");
    const saferRouteBtn = document.getElementById("saferRouteBtn");

    if (!currentRoutes.length) {
        warningBox.style.display = "none";
        saferRouteBtn.style.display = "none";
        return;
    }

    const defaultRouteCoords = currentRoutes[0].geometry.coordinates.map(coord => [coord[1], coord[0]]);
    const defaultRisk = getRouteRisk(defaultRouteCoords);

    if (defaultRisk === "high") {
        warningBox.style.display = "block";
        warningBox.innerHTML = `
            <strong>Warning:</strong> High severity potholes detected on the main route.
            Other route options are shown in different colors.
        `;
    } else if (defaultRisk === "medium") {
        warningBox.style.display = "block";
        warningBox.innerHTML = `
            <strong>Notice:</strong> Medium severity potholes detected on the main route.
            Check the alternative routes.
        `;
    } else {
        warningBox.style.display = "block";
        warningBox.innerHTML = `
            <strong>Safe Notice:</strong> Main route is relatively safer.
            Other route options are also shown.
        `;
    }

    safestRouteIndex = findSafestRouteIndex();

    if (safestRouteIndex !== null && safestRouteIndex > 0) {
        saferRouteBtn.style.display = "inline-block";
    } else {
        saferRouteBtn.style.display = "none";
    }
}

function findSafestRouteIndex() {
    if (!currentRoutes.length) return null;

    let bestIndex = 0;
    let bestScore = 999;

    currentRoutes.forEach((route, index) => {
        const routeCoords = route.geometry.coordinates.map(coord => [coord[1], coord[0]]);
        const risk = getRouteRisk(routeCoords);
        const score = riskScore(risk);

        if (score < bestScore) {
            bestScore = score;
            bestIndex = index;
        }
    });

    return bestIndex;
}

function showSaferRoute() {
    if (safestRouteIndex === null || safestRouteIndex >= routeLayers.length) {
        alert("No safer route available.");
        return;
    }

    routeLayers.forEach((layer, index) => {
        if (index === safestRouteIndex) {
            layer.setStyle({
                weight: 8,
                opacity: 1
            });
            layer.openPopup();
        } else {
            layer.setStyle({
                weight: index === 0 ? 5 : 4,
                opacity: 0.35
            });
        }
    });
}

function clearRoute() {
    document.getElementById("startLocation").value = "";
    document.getElementById("endLocation").value = "";

    const warningBox = document.getElementById("warningBox");
    const saferRouteBtn = document.getElementById("saferRouteBtn");

    warningBox.style.display = "none";
    warningBox.innerHTML = "";
    saferRouteBtn.style.display = "none";

    clearRouteLayersOnly();

    const bounds = potholeLayerGroup.getBounds();
    if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [20, 20] });
    } else {
        map.setView([11.0168, 76.9558], 13);
    }
}

function clearRouteLayersOnly() {
    routeLayers.forEach(layer => map.removeLayer(layer));
    routeLayers = [];
    currentRoutes = [];
    safestRouteIndex = null;
}

function isPointNearRoute(point, routeCoords, thresholdMeters) {
    for (const routePoint of routeCoords) {
        const distance = haversineDistance(point[0], point[1], routePoint[0], routePoint[1]);
        if (distance <= thresholdMeters) {
            return true;
        }
    }
    return false;
}

function haversineDistance(lat1, lon1, lat2, lon2) {
    const R = 6371000;
    const toRad = deg => deg * Math.PI / 180;

    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);

    const a =
        Math.sin(dLat / 2) * Math.sin(dLat / 2) +
        Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
        Math.sin(dLon / 2) * Math.sin(dLon / 2);

    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
}

function riskScore(risk) {
    if (risk === "high") return 3;
    if (risk === "medium") return 2;
    return 1;
}

function capitalize(value) {
    if (!value) return "";
    return value.charAt(0).toUpperCase() + value.slice(1);
}

document.addEventListener("DOMContentLoaded", initMap);