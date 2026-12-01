"""Bible Knowledge question bank (Old and New Testament, Christian living). Only well-known, widely agreed facts."""
from .core import Collector, pair_facts, sentence_facts, mcq, tf, order_facts

NUMBERS = [("How many books are in the Bible?", "66"), ("How many books are in the Old Testament?", "39"), ("How many books are in the New Testament?", "27"),
           ("How many books are in the Pentateuch (the Law)?", "5"), ("How many Gospels are in the New Testament?", "4"), ("How many disciples did Jesus choose?", "12"),
           ("How many sons did Jacob have, who became the heads of the tribes of Israel?", "12"), ("How many plagues did God send on Egypt?", "10"),
           ("For how many days and nights did it rain in Noah's flood?", "40"), ("For how many years did the Israelites wander in the wilderness?", "40 years"),
           ("For how many days did Jesus fast in the wilderness?", "40 days"), ("On which day of the week did Jesus rise from the dead?", "the first day (Sunday)"),
           ("How many days was Jonah inside the great fish?", "3 days"), ("How many fruit of the Spirit are listed in Galatians 5:22-23?", "9"),
           ("How many men did Gideon take to fight the Midianites?", "300"), ("How many times did Peter deny Jesus?", "3 times"), ("How many people did Jesus feed with five loaves and two fish?", "5000 men"),
           ("How many missionary journeys of Paul are described in the book of Acts?", "3")]

FIRSTS = [("What is the first book of the Bible?", "Genesis"), ("What is the last book of the Bible?", "Revelation"), ("What is the first book of the New Testament?", "Matthew"),
          ("What is the second book of the Bible, which tells of the escape from Egypt?", "Exodus"), ("Which is the longest book in the Bible, with 150 chapters?", "Psalms"),
          ("Who was the first man created by God?", "Adam"), ("Who was the first woman?", "Eve"), ("Who was the first king of Israel?", "Saul"), ("Who was the second king of Israel?", "David"),
          ("Who was the first Christian martyr?", "Stephen"), ("Who was the first murderer in the Bible?", "Cain"), ("Where was Jesus born?", "Bethlehem"), ("In which town did Jesus grow up?", "Nazareth"),
          ("Which river did John baptise Jesus in?", "the River Jordan"), ("Where was Jesus crucified?", "Golgotha (Calvary)"), ("Where did Jesus perform his first miracle, turning water into wine?", "Cana in Galilee")]

OT_PEOPLE = [("Noah", "built an ark to save his family and the animals from the flood"), ("Abraham", "was called by God to leave Ur and is called the father of faith"),
             ("Isaac", "was the son of Abraham and Sarah, born when they were old"), ("Jacob", "was renamed Israel and had twelve sons"),
             ("Joseph", "was sold by his brothers and later became governor in Egypt"), ("Moses", "led the Israelites out of Egypt and received the Law at Mount Sinai"),
             ("Aaron", "was the brother of Moses and the first high priest"), ("Joshua", "led the Israelites into Canaan after the death of Moses"),
             ("Gideon", "defeated the Midianites with only three hundred men"), ("Samson", "was a judge famous for his great strength"), ("Deborah", "was a prophetess and judge of Israel"),
             ("Ruth", "stayed loyal to her mother-in-law Naomi"), ("Samuel", "was the prophet who anointed Saul and David as kings"), ("Hannah", "was the mother of Samuel"),
             ("David", "killed the giant Goliath with a sling and a stone"), ("Solomon", "asked God for wisdom and built the temple in Jerusalem"),
             ("Elijah", "challenged the prophets of Baal on Mount Carmel"), ("Jonah", "was swallowed by a great fish after running away from God"), ("Daniel", "was thrown into the lions' den for praying to God"),
             ("Esther", "was a queen who saved the Jews from Haman's plot"), ("Nehemiah", "rebuilt the wall of Jerusalem"), ("Job", "remained faithful to God through great suffering"),
             ("Esau", "sold his birthright to Jacob for a meal of stew"), ("Lot's wife", "became a pillar of salt when she looked back at Sodom"), ("Abel", "was killed by his brother Cain"),
             ("Shadrach, Meshach and Abednego", "were thrown into a fiery furnace but were not burned"), ("Isaiah", "was a prophet who foretold the coming of the Messiah")]

NT_PEOPLE = [("Mary", "was the mother of Jesus"), ("Joseph", "was the husband of Mary, a carpenter of Nazareth"), ("John the Baptist", "prepared the way for Jesus and baptised him in the Jordan"),
             ("Peter", "was the disciple who denied Jesus three times and later led the early church"), ("Judas Iscariot", "betrayed Jesus for thirty pieces of silver"),
             ("Thomas", "doubted until he saw the risen Jesus"), ("Andrew", "was the brother of Simon Peter and a fisherman"), ("Matthew", "was a tax collector who became a disciple"),
             ("Zacchaeus", "was a short tax collector who climbed a sycamore tree to see Jesus"), ("Nicodemus", "was a Pharisee who came to Jesus by night"),
             ("Martha", "was the sister of Mary and Lazarus who served at Bethany"), ("Lazarus", "was raised from the dead by Jesus after four days in the tomb"),
             ("Paul", "was formerly called Saul and met Jesus on the road to Damascus"), ("Barnabas", "was called the son of encouragement and travelled with Paul"),
             ("Timothy", "was a young co-worker of Paul to whom two letters were written"), ("Stephen", "was stoned to death for preaching about Jesus"),
             ("Philip", "explained the scriptures to an Ethiopian official"), ("Cornelius", "was a Roman centurion who received the gospel through Peter"),
             ("Lydia", "was a seller of purple cloth who became a Christian in Philippi"), ("Luke", "was a physician who wrote a Gospel and the Acts of the Apostles"),
             ("Pontius Pilate", "was the Roman governor who sentenced Jesus to be crucified"), ("Herod the Great", "was the king who ordered the killing of the baby boys in Bethlehem"),
             ("Mary Magdalene", "was one of the first to see the empty tomb of Jesus"), ("Simeon", "took the baby Jesus in his arms in the temple and praised God"),
             ("Bartimaeus", "was a blind beggar healed by Jesus near Jericho"), ("Jairus", "was a synagogue leader whose daughter Jesus raised to life")]

PARABLES = [("The parable of the Good Samaritan", "teaches that we should show love and mercy to everyone, even strangers"),
            ("The parable of the Prodigal Son", "teaches that God forgives and welcomes back those who repent"), ("The parable of the Sower", "teaches how people receive the word of God in different ways"),
            ("The parable of the Lost Sheep", "shows that God cares for every person who is lost"), ("The parable of the Talents", "teaches that we must use well the gifts God gives us"),
            ("The parable of the Mustard Seed", "shows that the kingdom of God grows from a very small beginning"), ("The parable of the Ten Virgins", "teaches that we must always be ready for Christ's return"),
            ("The parable of the Rich Fool", "warns against greed and trusting in wealth"), ("The parable of the Persistent Widow", "teaches that we should keep praying and not give up"),
            ("The parable of the Pharisee and the Tax Collector", "teaches that God hears the humble prayer of a repentant heart"), ("The parable of the Two Builders", "teaches the importance of building one's life on the word of God")]

MIRACLES = [("Turning water into wine", "was done at a wedding in Cana"), ("Feeding the five thousand", "was done with five loaves and two fish"), ("Calming the storm", "showed that Jesus has power over wind and sea"),
            ("Raising Lazarus", "showed that Jesus has power over death at Bethany"), ("Healing the ten lepers", "was followed by only one returning to give thanks"),
            ("Walking on water", "was done on the Sea of Galilee, where Peter also stepped out of the boat"), ("Healing the paralysed man let down through the roof", "showed Jesus forgiving sins and healing")]

TERMS = [("The Pentateuch", "is the first five books of the Old Testament"), ("The Gospels", "are the four accounts of the life of Jesus"), ("The Epistles", "are the letters written to the early churches"),
         ("The Sabbath", "is the day of rest in the Old Testament, the seventh day"), ("Pentecost", "is the day the Holy Spirit came upon the disciples"), ("The Passover", "remembers how God freed Israel from Egypt"),
         ("The Last Supper", "was the final meal Jesus shared with his disciples before his death"), ("The Great Commission", "is Jesus' command to go and make disciples of all nations"),
         ("The Trinity", "is the belief in one God in three persons: Father, Son and Holy Spirit"), ("The Ascension", "is when Jesus went up into heaven forty days after his resurrection"),
         ("A prophet", "is a person who speaks God's message to the people"), ("A covenant", "is a binding agreement between God and his people"),
         ("Repentance", "means being sorry for sin and turning away from it"), ("Baptism", "is the act of washing with water as a sign of new life in Christ"),
         ("The Sermon on the Mount", "includes the Beatitudes and the Lord's Prayer"), ("A parable", "is a story with a spiritual meaning told by Jesus"),
         ("Grace", "is God's free and undeserved favour towards people"), ("Salvation", "is being saved from sin through Jesus Christ"), ("The tithe", "is a tenth of one's income given to God")]

WRITERS = [("Genesis", "tells of creation, the fall, the flood and the patriarchs"), ("Exodus", "tells how Moses led Israel out of Egypt"), ("Joshua", "tells of the conquest of Canaan"),
           ("Psalms", "is a book of songs and prayers, many written by David"), ("Proverbs", "is a book of wise sayings, many written by Solomon"), ("Acts", "tells of the early church after Jesus' ascension"),
           ("Romans", "is a letter of Paul to the church in Rome"), ("Revelation", "was written by John on the island of Patmos"), ("Esther", "tells how a Jewish queen saved her people"),
           ("Jonah", "tells of a prophet sent to the city of Nineveh"), ("Ruth", "tells the story of a Moabite woman and her mother-in-law"), ("Nehemiah", "tells how the wall of Jerusalem was rebuilt")]

CREATION = [("the first day", "light"), ("the second day", "the sky (firmament)"), ("the third day", "dry land and plants"), ("the fourth day", "the sun, moon and stars"),
            ("the fifth day", "fish and birds"), ("the sixth day", "land animals and human beings")]

GOSPEL_WRITERS = [("Matthew", "a tax collector and one of the twelve disciples"), ("Luke", "a doctor and companion of Paul"), ("John", "the disciple whom Jesus loved"), ("Mark", "a companion of Peter and Paul")]

SPIRIT_FRUIT = ["love", "joy", "peace", "patience", "kindness", "goodness", "faithfulness", "gentleness", "self-control"]

PLAGUES = ["blood", "frogs", "gnats", "flies", "livestock disease"]
KINGS = [("Saul", "David", "Solomon")]


def extra(rng):
    out = []
    out.append(order_facts(1, "Old Testament", "The Creation", "easy", "Put these things in the order God created them.", ["light", "sky", "dry land and plants", "sun, moon and stars", "fish and birds", "human beings"],
                           "God created light first and human beings on the sixth day."))
    out.append(order_facts(2, "Old Testament", "The Exodus", "medium", "Put these first five plagues of Egypt in the order they happened.", ["water turned to blood", "frogs", "gnats", "flies", "death of livestock"],
                           "The first five plagues were blood, frogs, gnats, flies and the death of livestock."))
    out.append(order_facts(2, "Old Testament", "Kings of Israel", "easy", "Put the first three kings of Israel in order.", ["Saul", "David", "Solomon"], "Israel's first three kings were Saul, David and Solomon."))
    out.append(order_facts(3, "New Testament", "Life of Jesus", "medium", "Put these events in the life of Jesus in order.", ["His birth in Bethlehem", "His baptism in the Jordan", "The Sermon on the Mount", "The Last Supper", "The crucifixion", "The resurrection"],
                           "These events follow the order of Jesus' life in the Gospels."))
    out.append(mcq(2, "Christian living", "The fruit of the Spirit", "easy", "Which of these is a fruit of the Spirit?", "self-control", ["pride", "jealousy", "anger"], "Galatians 5:22-23 lists love, joy, peace, patience, kindness, goodness, faithfulness, gentleness and self-control.", rng))
    for fr in SPIRIT_FRUIT:
        wrong = [w for w in ("pride", "jealousy", "anger", "greed", "envy", "hatred")]
        rng.shuffle(wrong)
        out.append(mcq(2, "Christian living", "The fruit of the Spirit", "easy", "Which of these is a fruit of the Spirit listed in Galatians 5?", fr, wrong[:3], "Galatians 5:22-23 lists the fruit of the Spirit.", rng))
        out.append(tf(2, "Christian living", "The fruit of the Spirit", "easy", f"{fr[0].upper() + fr[1:]} is a fruit of the Spirit.", True, "Galatians 5:22-23 lists the fruit of the Spirit."))
    for w in ("pride", "jealousy", "anger", "greed", "envy", "hatred"):
        out.append(tf(2, "Christian living", "The fruit of the Spirit", "easy", f"{w[0].upper() + w[1:]} is a fruit of the Spirit.", False, "The fruit of the Spirit are love, joy, peace, patience, kindness, goodness, faithfulness, gentleness and self-control."))
    out.append(mcq(2, "Old Testament", "The Ten Commandments", "medium", "Which of these is one of the Ten Commandments?", "You shall not steal", ["Blessed are the meek", "Go and make disciples of all nations", "Pray without ceasing"],
                   "'You shall not steal' is in Exodus 20.", rng))
    out.append(mcq(2, "Old Testament", "The Ten Commandments", "medium", "Where did Moses receive the Ten Commandments from God?", "Mount Sinai", ["Mount Carmel", "Mount Zion", "the Mount of Olives"], "God gave the Law to Moses on Mount Sinai.", rng))
    out.append(mcq(2, "New Testament", "The Lord's Prayer", "easy", "The Lord's Prayer begins with the words ____.", "Our Father in heaven", ["Blessed are the poor", "The Lord is my shepherd", "In the beginning"],
                   "Jesus taught his disciples to pray 'Our Father in heaven' (Matthew 6).", rng))
    out.append(mcq(2, "Old Testament", "The Flood", "easy", "What sign did God give Noah that he would never again destroy the earth with a flood?", "a rainbow", ["a star", "a burning bush", "a pillar of cloud"], "God set the rainbow in the clouds as the sign of his covenant.", rng))
    out.append(mcq(2, "Old Testament", "Moses", "easy", "How did God first speak to Moses in Midian?", "through a burning bush", ["through a whirlwind", "through a dream", "through a donkey"], "God spoke to Moses from a bush that burned but was not consumed (Exodus 3).", rng))
    out.append(mcq(3, "New Testament", "The Early Church", "medium", "What happened on the Day of Pentecost?", "The Holy Spirit came upon the disciples", ["Jesus was baptised", "The temple veil was torn", "Peter was released from prison"], "The Holy Spirit filled the disciples (Acts 2).", rng))
    out.append(mcq(3, "New Testament", "Paul", "medium", "Who was Paul before he became a Christian?", "Saul, a persecutor of the church", ["a fisherman called Simon", "a tax collector", "a Roman soldier"], "Saul persecuted Christians until he met Jesus on the road to Damascus.", rng))
    return [x for x in out if x]


def generate(rng, target):
    col = Collector("Bible Knowledge", target)
    facts = []
    facts += pair_facts(rng, 1, "General Bible knowledge", "Numbers in the Bible", "medium", NUMBERS, "{k}", None, tf_true=None, expl="{k} {v}.")
    facts += pair_facts(rng, 1, "General Bible knowledge", "Firsts and places", "easy", FIRSTS, "{k}", None, fill=True, tf_true=None, expl="{k} {v}.")
    facts += pair_facts(rng, 1, "Old Testament", "The Creation", "easy", CREATION, "What did God create on {k}?", "On which day did God create {v}?", fill=False,
                        tf_true="On {k} God created {v}.", tf_false=True, expl="On {k} God created {v}.", matching_prompt="Match each day of creation with what God made.", matching_sets=0)
    facts += sentence_facts(rng, 1, "Old Testament", "People of the Old Testament", "easy", "Old Testament person", OT_PEOPLE, matching_sets=10)
    facts += sentence_facts(rng, 2, "New Testament", "People of the New Testament", "medium", "New Testament person", NT_PEOPLE, matching_sets=10)
    facts += sentence_facts(rng, 3, "New Testament", "Parables of Jesus", "medium", "parable", PARABLES, matching_sets=5)
    facts += sentence_facts(rng, 3, "New Testament", "Miracles of Jesus", "medium", "miracle", MIRACLES, matching_sets=0)
    facts += sentence_facts(rng, 1, "General Bible knowledge", "Bible terms", "easy", "Bible term", TERMS, matching_sets=8)
    facts += sentence_facts(rng, 2, "General Bible knowledge", "Books of the Bible", "medium", "book of the Bible", WRITERS, matching_sets=3)
    facts += extra(rng)
    for f in facts:
        col.add(f)
    return col.specs
