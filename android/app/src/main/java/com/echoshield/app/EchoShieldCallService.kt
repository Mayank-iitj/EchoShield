package com.echoshield.app

import android.content.Context
import android.database.Cursor
import android.net.Uri
import android.provider.ContactsContract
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
    private val BACKEND_URL = "https://api.echoshield.com/v1/check" // Production endpoint

    override fun onScreenCall(callDetails: Call.Details) {
        val phoneNumber = callDetails.handle.schemeSpecificPart
        Log.d(TAG, "Intercepted incoming call from: $phoneNumber")

        // 1. Check if the number is in contacts
        if (isNumberInContacts(this, phoneNumber)) {
            Log.d(TAG, "Number $phoneNumber found in contacts. Allowing call.")
            respondToCall(callDetails, CallResponse.Builder().build())
            return
        }

        // 2. Query the EchoShield backend
        val json = JSONObject()
        json.put("phone_number", phoneNumber)
        val body = json.toString().toRequestBody("application/json; charset=utf-8".toMediaTypeOrNull())

        val request = Request.Builder()
            .url(BACKEND_URL)
            .post(body)
            .build()

        client.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: OkHttpCall, e: IOException) {
                Log.e(TAG, "Network request failed for $phoneNumber", e)
                // If backend fails, allow the call by default to avoid blocking legit calls
                respondToCall(callDetails, CallResponse.Builder().build())
            }

            override fun onResponse(call: OkHttpCall, response: Response) {
                if (response.isSuccessful) {
                    val responseBody = response.body?.string() ?: ""
                    try {
                        val jsonResponse = JSONObject(responseBody)
                        val isScam = jsonResponse.optBoolean("is_scam", false)
                        val riskScore = jsonResponse.optDouble("risk_score", 0.0)

                        Log.d(TAG, "Backend check for $phoneNumber - isScam: $isScam, riskScore: $riskScore")

                        if (isScam || riskScore > 0.8) {
                            rejectCall(callDetails, phoneNumber)
                        } else {
                            allowCall(callDetails, phoneNumber)
                        }
                    } catch (e: Exception) {
                        Log.e(TAG, "JSON Parsing error for $phoneNumber", e)
                        allowCall(callDetails, phoneNumber)
                    }
                } else {
                    Log.e(TAG, "Backend returned error ${response.code} for $phoneNumber")
                    allowCall(callDetails, phoneNumber)
                }
            }
        })
    }

    private fun allowCall(callDetails: Call.Details, phoneNumber: String) {
        respondToCall(callDetails, CallResponse.Builder().build())
        Log.d(TAG, "Call from $phoneNumber ALLOWED")
    }

    private fun rejectCall(callDetails: Call.Details, phoneNumber: String) {
        val rejectResponse = CallResponse.Builder()
            .setDisallowCall(true)
            .setRejectCall(true)
            .setSkipCallLog(false)
            .setSkipNotification(true)
            .build()
        respondToCall(callDetails, rejectResponse)
        Log.d(TAG, "Call from $phoneNumber REJECTED as potential scam/deepfake")
    }

    private fun isNumberInContacts(context: Context, phoneNumber: String): Boolean {
        val uri = Uri.withAppendedPath(ContactsContract.PhoneLookup.CONTENT_FILTER_URI, Uri.encode(phoneNumber))
        val projection = arrayOf(ContactsContract.PhoneLookup.DISPLAY_NAME)
        var cursor: Cursor? = null
        try {
            cursor = context.contentResolver.query(uri, projection, null, null, null)
            if (cursor != null && cursor.count > 0) {
                return true
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error checking contacts", e)
        } finally {
            cursor?.close()
        }
        return false
    }
}
