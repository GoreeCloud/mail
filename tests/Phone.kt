// Asks the engine on Android the same questions as on Linux and compares every answer. SPDX-License-Identifier: Apache-2.0
import com.goreecloud.mail.engine.*
import java.io.File
import java.util.concurrent.atomic.AtomicInteger

fun unhex(s: String) = String(ByteArray(s.length / 2) { s.substring(it * 2, it * 2 + 2).toInt(16).toByte() }, Charsets.UTF_8)
fun answer(q: List<String>): String = Message.read(q[0], q[1], q[2], q[3], q[4]).use { m -> listOf(m.code(), m.held().toString(), m.trust(), m.reason(), m.site(), m.minutes().toString()).joinToString("\u0001") }

// Filtering, sorting, grouping and snoozing: the questions and answers of tests/organize.py.
fun organize(file: String) {
    var box: Mailbox? = null; var n = 0; var bad = 0; var slow = 0L
    for (l in File(file).readLines()) {
        val a = l.split('\t').map(::unhex); val yes = { i: Int -> a[i] == "True" }
        when (a[0]) {
            "N" -> { box?.close(); box = Mailbox.new(a[1].toLong()) }
            "T" -> box!!.setNow(a[1].toLong())
            "A" -> box!!.add(a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9].toLong(), a[10].toLong(), a[11].toLong())
            else -> {
                val at = System.nanoTime()
                val got = try {
                    if (a[0] == "S") MailEngine.snoozeUntil(a[1].toLong(), a[2], a[3].toLong(), a[4].toLong()).toString() else {
                        val m = box!!; m.arrange(a[1], a[2], yes(3), a[4], yes(5))
                        (0 until m.rows()).joinToString(",") { m.row(it).toString() } + "|" + (0 until m.groups()).joinToString("|") { listOf(m.groupKey(it), m.groupName(it), m.groupStart(it), m.groupSize(it), m.groupUnread(it)).joinToString(";") }
                    }
                } catch (e: CodiException) { "no: " + (if (e.stopped) "STOPPED " else "") + e.message }
                slow = maxOf(slow, System.nanoTime() - at); n++
                if (got != a.last()) { bad++; if (bad < 4) println("different: ${a.dropLast(1).joinToString(" ").take(200)} got ${got.take(200)} want ${a.last().take(200)}") }
            }
        }
    }
    box?.close(); println("$n questions about lists and times, $bad different, the slowest ${slow / 1000} us")
}

fun main(args: Array<String>) {
    if (args.size > 1) organize(args[1])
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
