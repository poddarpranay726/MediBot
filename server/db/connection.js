/** @format */
import mongoose from "mongoose";

// Cache the connection to reuse in serverless environments (Vercel)
let cached = global.mongoose;

if (!cached) {
	cached = global.mongoose = { conn: null, promise: null };
}

const connectToDatabase = async () => {
	const MONGODB_URI = process.env.MONGODB_URI;

	if (!MONGODB_URI) {
		throw new Error("Please define the MONGODB_URI environment variable");
	}

	// If already connected, return cached connection
	if (cached.conn) {
		return cached.conn;
	}

	// If connection is in progress, wait for it
	if (!cached.promise) {
		const opts = {
			bufferCommands: false, // Disable mongoose buffering for serverless
			maxPoolSize: 10, // Maintain up to 10 socket connections
			serverSelectionTimeoutMS: 5000, // Keep trying to send operations for 5 seconds
			socketTimeoutMS: 45000, // Close sockets after 45 seconds of inactivity
			family: 4, // Use IPv4, skip trying IPv6
		};

		cached.promise = mongoose
			.connect(MONGODB_URI, opts)
			.then((mongoose) => {
				console.log("✅ Connected to MongoDB");
				return mongoose;
			})
			.catch((error) => {
				console.error("❌ MongoDB connection error:", error);
				cached.promise = null; // Reset promise on error
				throw error;
			});
	}

	try {
		cached.conn = await cached.promise;
	} catch (e) {
		cached.promise = null;
		throw e;
	}

	return cached.conn;
};

const disconnectFromDatabase = async () => {
	if (cached.conn) {
		await mongoose.disconnect();
		cached.conn = null;
		cached.promise = null;
		console.log("Disconnected from MongoDB");
	}
};

export { connectToDatabase, disconnectFromDatabase };
