package com.example.echoshield

import android.telecom.Call
import android.telecom.CallScreeningService
import android.util.Log
import okhttp3.Call as OkHttpCall
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import org.json.JSONObject
import java.io.IOException

class EchoShieldCallService : CallScreeningService() {
    private val client = OkHttpClient()
    private val TAG = "EchoShieldCallService"

    override fun onScreenCall(callDetails: Call.Details) {
        val phoneNumber = callDetails.handle.schemeSpecificPart
        Log.d(TAG, "Intercepted incoming call from: $phoneNumber")

        // In a real device, you'd check contacts first before hitting the API.
        // For now, we query the EchoShield backend immediately.

        val json = JSONObject()
        json.put("phone_number", phoneNumber)
        val body = json.toString().toRequestBody("application/json; charset=utf-8".toMediaTypeOrNull())

        // Use 10.0.2.2 for Android Emulator connecting to localhost
        val request = Request.Builder()
            .url("http://10.0.2.2:8000/phonebook/check")
            .post(body)
            .build()

        client.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: OkHttpCall, e: IOException) {
                Log.e(TAG, "Network request failed", e)
                // If backend fails, allow the call by default
                respondToCall(callDetails, CallResponse.Builder().build())
            }

            override fun onResponse(call: OkHttpCall, response: Response) {
                if (response.isSuccessful) {
                    val responseBody = response.body?.string() ?: ""
                    try {
                        val jsonResponse = JSONObject(responseBody)
                        val isScam = jsonResponse.optBoolean("is_scam", false)
                        val riskScore = jsonResponse.optDouble("risk_score", 0.0)

                        Log.d(TAG, "Backend check - isScam: $isScam, riskScore: $riskScore")

                        if (isScam || riskScore > 0.8) {
                            // Reject the call silently
                            val rejectResponse = CallResponse.Builder()
                                .setDisallowCall(true)
                                .setRejectCall(true)
                                .setSkipCallLog(false)
                                .setSkipNotification(true)
                                .build()
                            respondToCall(callDetails, rejectResponse)
                            Log.d(TAG, "Call from $phoneNumber REJECTED as Scam")
                        } else {
                            // Allow the call
                            respondToCall(callDetails, CallResponse.Builder().build())
                            Log.d(TAG, "Call from $phoneNumber ALLOWED")
                        }
                    } catch (e: Exception) {
                        Log.e(TAG, "JSON Parsing error", e)
                        respondToCall(callDetails, CallResponse.Builder().build())
                    }
                } else {
                    Log.e(TAG, "Backend returned error: ${response.code}")
                    respondToCall(callDetails, CallResponse.Builder().build())
                }
            }
        })
    }
}
