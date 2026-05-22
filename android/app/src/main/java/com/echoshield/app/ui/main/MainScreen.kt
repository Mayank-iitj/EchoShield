package com.echoshield.app.ui.main

import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.History
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.echoshield.app.R

@Composable
fun MainScreen(
    modifier: Modifier = Modifier,
    riskScore: Float = 0.15f,
    status: String = stringResource(R.string.monitoring),
    recentAlerts: List<String> = listOf("Blocked: +1-555-0199 (Scam)", "Blocked: +91 98765 43210 (Deepfake)"),
    isProtectionEnabled: Boolean = false,
    onEnableProtectionClick: () -> Unit = {}
) {
    val riskColor by animateColorAsState(
        targetValue = when {
            riskScore >= 0.75f -> Color(0xFFD32F2F) // Red
            riskScore >= 0.45f -> Color(0xFFFFA000) // Amber
            else -> Color(0xFF388E3C) // Green
        },
        label = "RiskColor"
    )

    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            text = stringResource(R.string.main_title),
            style = MaterialTheme.typography.headlineLarge,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.primary
        )
        
        Spacer(modifier = Modifier.height(24.dp))

        // Risk Meter
        Box(
            contentAlignment = Alignment.Center,
            modifier = Modifier
                .size(200.dp)
                .clip(CircleShape)
                .background(riskColor.copy(alpha = 0.1f))
        ) {
            CircularProgressIndicator(
                progress = { riskScore },
                modifier = Modifier.size(180.dp),
                color = riskColor,
                strokeWidth = 12.dp,
                trackColor = riskColor.copy(alpha = 0.2f),
            )
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = "${(riskScore * 100).toInt()}%",
                    style = MaterialTheme.typography.displayMedium,
                    fontWeight = FontWeight.Bold,
                    color = riskColor
                )
                Text(
                    text = stringResource(R.string.risk_level),
                    style = MaterialTheme.typography.bodyLarge,
                    color = riskColor
                )
            }
        }

        Spacer(modifier = Modifier.height(32.dp))

        // Status Card
        StatusCard(status, riskColor)

        Spacer(modifier = Modifier.height(24.dp))

        if (!isProtectionEnabled) {
            Button(
                onClick = onEnableProtectionClick,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            ) {
                Text(stringResource(R.string.enable_protection))
            }
            Spacer(modifier = Modifier.height(24.dp))
        }

        // Recent Activity
        Text(
            text = stringResource(R.string.recent_activity),
            style = MaterialTheme.typography.titleLarge,
            modifier = Modifier.align(Alignment.Start),
            fontWeight = FontWeight.SemiBold
        )
        
        Spacer(modifier = Modifier.height(8.dp))

        LazyColumn(
            modifier = Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(recentAlerts) { alert ->
                ActivityItem(alert)
            }
        }
    }
}

@Composable
fun StatusCard(status: String, color: Color) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = color.copy(alpha = 0.05f))
    ) {
        Row(
            modifier = Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = if (color == Color(0xFF388E3C)) Icons.Default.Shield else Icons.Default.Warning,
                contentDescription = null,
                tint = color,
                modifier = Modifier.size(32.dp)
            )
            Spacer(modifier = Modifier.width(16.dp))
            Column {
                Text(
                    text = stringResource(R.string.system_status),
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Text(
                    text = status,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    color = color
                )
            }
        }
    }
}

@Composable
fun ActivityItem(text: String) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f)
    ) {
        Row(
            modifier = Modifier.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = Icons.Default.History,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.primary,
                modifier = Modifier.size(20.dp)
            )
            Spacer(modifier = Modifier.width(12.dp))
            Text(text = text, style = MaterialTheme.typography.bodyMedium)
        }
    }
}
