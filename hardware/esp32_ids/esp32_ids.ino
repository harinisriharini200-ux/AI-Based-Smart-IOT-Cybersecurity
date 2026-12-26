#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include <ArduinoJson.h>
#include <esp_system.h>
const char* WIFI_NAME="Redmi";
const char* WIFI_PASSWORD="harinisathya";
const char* SERVER="http://10.25.58.203:5000/api/telemetry";
const char* TOKEN="e57a8f9a3f5b53c1d77b4bc95f6a6e25";
const int GREEN=25, RED=26, BUZZER=27;
DHT dht(4,DHT11);
String sessionId, outputState="offline";
unsigned long sequence=0;
void output(String state){
  outputState=state;
  digitalWrite(GREEN,state=="normal"?HIGH:LOW);
  digitalWrite(RED,state=="alert"?HIGH:LOW);
  digitalWrite(BUZZER,state=="alert"?HIGH:LOW);
}
void setup(){
  Serial.begin(115200); pinMode(GREEN,OUTPUT); pinMode(RED,OUTPUT); pinMode(BUZZER,OUTPUT);
  output("offline"); dht.begin();
  sessionId=String(esp_random(),HEX)+"-"+String(esp_random(),HEX);
  WiFi.mode(WIFI_STA); WiFi.begin(WIFI_NAME,WIFI_PASSWORD);
}
void loop(){
  if(WiFi.status()!=WL_CONNECTED){output("offline"); Serial.println("Waiting for Wi-Fi"); delay(5000); return;}
  float t=dht.readTemperature(),h=dht.readHumidity();
  if(isnan(t)||isnan(h)){output("offline"); Serial.println("DHT11 read failed"); delay(5000); return;}
  JsonDocument data;
  data["device_id"]="ESP32-001"; data["session"]=sessionId; data["seq"]=++sequence;
  data["temperature"]=t; data["humidity"]=h; data["output"]=outputState;
  String body; serializeJson(data,body);
  HTTPClient http; http.begin(SERVER); http.setTimeout(3000);
  http.addHeader("Content-Type","application/json"); http.addHeader("X-Device-Token",TOKEN);
  int code=http.POST(body); String response=http.getString();
  Serial.printf("HTTP %d | ",code); Serial.println(response);
  JsonDocument result;
  if(code>0 && !deserializeJson(result,response) && result["alert"].is<bool>()){
    output(result["alert"].as<bool>()?"alert":(code==200?"normal":"offline"));
  }else{output("offline");}
  http.end(); delay(5000);
}
