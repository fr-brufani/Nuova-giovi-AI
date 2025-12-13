# Struttura Firestore Attuale

Esportata il: 2025-12-13

## Collections Root

### 1. `clients/` (Collection Root)
**Path**: `clients/{docId}`

**Campi rilevati**:
- `assignedHostId`
- `assignedPropertyId`
- `createdAt`
- `email`
- `importedFrom`
- `isTest`
- `lastUpdatedAt`
- `name`
- `reservationId`
- `role`

---

### 2. `hostEmailIntegrations/` (Collection Root)
**Path**: `hostEmailIntegrations/{docId}`

**Campi rilevati**:
- `createdAt`
- `emailAddress`
- `encryptedAccessToken`
- `encryptedRefreshToken`
- `hostId`
- `lastHistoryIdProcessed`
- `pmsProvider`
- `provider`
- `scopes`
- `status`
- `tokenExpiryDate`
- `updatedAt`
- `watchSubscription`

**Subcollections**:
- `hostEmailIntegrations/{docId}/processedMessageIds`

---

### 3. `hosts/` (Collection Root)
**Path**: `hosts/{docId}`

**Campi rilevati**:
- `createdAt`
- `displayName`
- `email`
- `hostId`
- `isTest`
- `lastLoginAt`
- `role`
- `schemaVersion`

---

### 4. `oauthStates/` (Collection Root)
**Path**: `oauthStates/{docId}`

**Campi rilevati**:
- `createdAt`
- `expiresAt`
- `hostUid`

---

### 5. `properties/` (Collection Root)
**Path**: `properties/{docId}`

**Campi rilevati**:
- `accessCode`
- `accessInstructions`
- `address`
- `allowEarlyCheckin`
- `allowLateCheckout`
- `areaServices`
- `bathrooms`
- `bedrooms`
- `capacity`
- `checkInTime`
- `checkOutTime`
- `city`
- `cleaningAgencyName`
- `cleaningContactName`
- `cleaningContactPhone`
- `cleaningSchedule`
- `country`
- `createdAt`
- `emergencyNotes`
- `hostId`
- `instructions`
- `interiorNotes`
- `luggageDropOffInstructions`
- `name`
- `parkingAvailable`
- `parkingCost`
- `parkingDistance`
- `schemaVersion`
- `status`
- `timezone`
- `updatedAt`

**Subcollections**:
- `properties/{docId}/conversations`

---

### 5.1 `properties/.../conversations/.../messages/` (Deep Subcollection)
**Path**: `properties/{propertyId}/conversations/{conversationId}/messages/{messageId}`

**Campi rilevati**:
- `aiAction`
- `aiResponse`
- `aiTimestamp`
- `context`
- `createdAt`
- `geminiMetadata`
- `guestMessage`
- `guestTimestamp`
- `isTest`
- `prompt`
- `quality`
- `reservationId`
- `source`
- `timestamp`

---

### 6. `propertyNameMappings/` (Collection Root)
**Path**: `propertyNameMappings/{docId}`

**Campi rilevati**:
- `action`
- `createdAt`
- `extractedName`
- `extractedNameLower`
- `hostId`
- `notes`
- `targetPropertyId`
- `updatedAt`

---

### 7. `reservations/` (Collection Root)
**Path**: `reservations/{docId}`

**Campi rilevati**:
- `clientId`
- `clientName`
- `createdAt`
- `endDate`
- `hostId`
- `importedFrom`
- `lastUpdatedAt`
- `propertyId`
- `propertyName`
- `reservationId`
- `sourceChannel`
- `startDate`
- `status`
- `threadId`
- `totalPrice`
- `voucherId`

---

