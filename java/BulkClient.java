import java.net.URI;
import java.net.http.*;
import java.nio.file.*;

/**
 * Java client: reads a CSV and downloads the certificates ZIP from the API.
 * Needs Java 11+, no external libraries.
 * Usage: javac BulkClient.java && java BulkClient http://localhost:5000 EVENT_ID participants.csv out.zip
 */
public class BulkClient {
    public static void main(String[] a) throws Exception {
        if (a.length < 4) {
            System.out.println("Usage: java BulkClient <baseUrl> <eventId> <csvFile> <outZip>");
            return;
        }
        String boundary = "----vvce" + System.nanoTime();
        byte[] csv = Files.readAllBytes(Path.of(a[2]));
        String head = "--" + boundary + "\r\nContent-Disposition: form-data; name=\"file\"; filename=\"p.csv\"\r\n"
                + "Content-Type: text/csv\r\n\r\n";
        String tail = "\r\n--" + boundary + "--\r\n";
        byte[] body = new byte[head.length() + csv.length + tail.length()];
        System.arraycopy(head.getBytes(), 0, body, 0, head.length());
        System.arraycopy(csv, 0, body, head.length(), csv.length);
        System.arraycopy(tail.getBytes(), 0, body, head.length() + csv.length, tail.length());

        HttpRequest req = HttpRequest.newBuilder(URI.create(a[0] + "/api/events/" + a[1] + "/bulk"))
                .header("Content-Type", "multipart/form-data; boundary=" + boundary)
                .POST(HttpRequest.BodyPublishers.ofByteArray(body)).build();
        HttpResponse<Path> res = HttpClient.newHttpClient()
                .send(req, HttpResponse.BodyHandlers.ofFile(Path.of(a[3])));
        System.out.println("HTTP " + res.statusCode() + " -> " + res.body());
    }
}
