// Asks the engine on Android the same questions as on Linux and compares every answer. SPDX-License-Identifier: Apache-2.0
import com.goreecloud.mail.engine.*
import java.io.File
import java.util.concurrent.atomic.AtomicInteger

fun unhex(s: String) = String(ByteArray(s.length / 2) { s.substring(it * 2, it * 2 + 2).toInt(16).toByte() }, Charsets.UTF_8)
fun answer(q: List<String>): String = Message.read(q[0], q[1], q[2], q[3], q[4]).use { m -> listOf(m.code(), m.held().toString(), m.trust(), m.reason(), m.site(), m.minutes().toString()).joinToString("\u0001") }

fun main(args: Array<String>) {
    val all = File(args[0]).readLines().map { l -> l.split('\t').map(::unhex) }
    var bad = 0; var slow = 0L; val times = LongArray(all.size)
    for ((i, q) in all.withIndex()) {
        val at = System.nanoTime(); val got = answer(q); times[i] = System.nanoTime() - at
        if (got != q[5]) { bad++; if (bad < 4) println("different: ${q[3].take(60)} got ${got.replace('\u0001', '|')} want ${q[5].replace('\u0001', '|')}") }
    }
    times.sort(); slow = times.last()
    // An app reads several messages at once.
    val apart = AtomicInteger(); val threads = List(4) { k -> Thread { for (i in k until all.size step 2) if (answer(all[i]) != all[i][5]) apart.incrementAndGet() } }
    threads.forEach { it.start() }; threads.forEach { it.join() }
    println("${all.size} messages, $bad different, ${apart.get()} different from four threads")
    println("half take under ${times[times.size / 2] / 1000} us, 99 of 100 under ${times[times.size * 99 / 100] / 1000} us, the slowest ${slow / 1000} us")
}
