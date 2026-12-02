import { useEffect, useRef } from "react";
import { HandLandmarker } from "@mediapipe/tasks-vision";

export default function HandLandmarkOverlay({ videoRef, hands }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const videoElement = videoRef?.current;
    const canvasElement = canvasRef.current;

    if (!videoElement || !canvasElement) {
      return;
    }

    const width = videoElement.videoWidth;
    const height = videoElement.videoHeight;

    if (width === 0 || height === 0) {
      return;
    }

    // Match the canvas bitmap size to the source video dimensions.
    if (canvasElement.width !== width || canvasElement.height !== height) {
      canvasElement.width = width;
      canvasElement.height = height;
    }

    const context = canvasElement.getContext("2d");
    if (!context) {
      return;
    }

    context.clearRect(0, 0, width, height);

    // The official connection list describes which landmark indices connect.
    const connections = HandLandmarker.HAND_CONNECTIONS;
    const handColors = ["#20d6a2", "#4da3ff"];

    hands.forEach((hand, handIndex) => {
      const landmarks = hand.landmarks;
      if (!Array.isArray(landmarks) || landmarks.length !== 21) {
        return;
      }

      const color = handColors[handIndex % handColors.length];

      // Draw bones/connections first so the points appear above the lines.
      context.beginPath();
      connections.forEach((connection) => {
        const start = landmarks[connection.start];
        const end = landmarks[connection.end];

        if (!start || !end) {
          return;
        }

        context.moveTo(start.x * width, start.y * height);
        context.lineTo(end.x * width, end.y * height);
      });
      context.strokeStyle = color;
      context.lineWidth = Math.max(2, width / 450);
      context.lineCap = "round";
      context.lineJoin = "round";
      context.stroke();

      // Draw all 21 landmark circles.
      landmarks.forEach((point, pointIndex) => {
        const radius = pointIndex === 0 ? width / 125 : width / 190;

        context.beginPath();
        context.arc(
          point.x * width,
          point.y * height,
          Math.max(2, radius),
          0,
          Math.PI * 2
        );
        context.fillStyle = pointIndex === 0 ? "#ffffff" : color;
        context.fill();
        context.lineWidth = Math.max(1, width / 900);
        context.strokeStyle = "#10202d";
        context.stroke();
      });
    });
  }, [hands, videoRef]);

  return (
    <canvas
      ref={canvasRef}
      className="hand-landmark-canvas"
      aria-hidden="true"
    />
  );
}