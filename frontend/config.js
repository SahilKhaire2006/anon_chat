// Runtime configuration for S3 / CloudFront static deployment.
// During CI/CD (Jenkins), replace wsUrl with your EC2 or CloudFront WebSocket endpoint,
// e.g. "wss://chat-api.example.com/ws" or "ws://<EC2_PUBLIC_IP>:8000/ws".
window.CHAT_CONFIG = {
  wsUrl: ""
};
